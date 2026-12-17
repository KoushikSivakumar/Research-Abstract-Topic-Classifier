"""Thin Groq SDK adapter with bounded retries and credential-safe errors."""
from __future__ import annotations

import time
from typing import Callable

from groq import Groq
from groq import APIConnectionError, APITimeoutError, RateLimitError, APIStatusError


class GroqRequestError(RuntimeError):
    pass


def create_client(api_key: str) -> Groq:
    if not api_key or not api_key.strip():
        raise GroqRequestError("GROQ_API_KEY is not configured.")
    return Groq(api_key=api_key.strip(), max_retries=0, timeout=45.0)


def complete(client: Groq, model: str, system_prompt: str, user_prompt: str,
             *, json_mode: bool = True, sleep: Callable[[float], None] = time.sleep) -> str:
    """Send one bounded request; retry transient network, rate limit and server errors."""
    kwargs = {
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        "temperature": 0.1,
        "max_tokens": 1000,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    for attempt in range(3):
        try:
            response = client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content if response.choices else None
            if not content or not content.strip():
                raise GroqRequestError("Groq returned an empty response.")
            return content
        except RateLimitError as exc:
            if attempt == 2:
                raise GroqRequestError("Groq rate limit reached. Wait briefly, then retry.") from exc
            sleep(1.5 * (2 ** attempt))
        except (APIConnectionError, APITimeoutError) as exc:
            if attempt == 2:
                raise GroqRequestError("Could not reach Groq. Check your connection and retry.") from exc
            sleep(1.0 * (2 ** attempt))
        except APIStatusError as exc:
            if exc.status_code in (401, 403):
                raise GroqRequestError("Groq authentication failed. Check the configured API key and model access.") from exc
            if exc.status_code >= 500 and attempt < 2:
                sleep(1.0 * (2 ** attempt))
                continue
            raise GroqRequestError(f"Groq request failed (HTTP {exc.status_code}). Check model access and try again.") from exc
    raise GroqRequestError("Groq request failed after retries.")
