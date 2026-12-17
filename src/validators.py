"""Strict parsers and dataset-grounding checks for model outputs."""
from __future__ import annotations

import json
import re
from typing import Any


class ModelOutputError(ValueError):
    """The model response does not meet the expected schema or constraints."""


def parse_json_object(text: str) -> dict[str, Any]:
    if not isinstance(text, str) or not text.strip():
        raise ModelOutputError("The model returned an empty response.")
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ModelOutputError("The model response was not valid JSON.") from exc
    if not isinstance(result, dict):
        raise ModelOutputError("Expected a JSON object.")
    return result


def validate_classification(payload: dict[str, Any], taxonomy: list[str]) -> dict[str, Any]:
    topics = payload.get("topics")
    rationale = payload.get("rationale")
    if not isinstance(topics, list) or not 1 <= len(topics) <= 3:
        raise ModelOutputError("Classification must contain 1 to 3 topic tags.")
    if any(not isinstance(tag, str) or tag not in taxonomy for tag in topics):
        raise ModelOutputError("Classification included a tag outside the current taxonomy.")
    if len(set(topics)) != len(topics):
        raise ModelOutputError("Classification contained duplicate tags.")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ModelOutputError("Classification rationale is missing.")
    return {"topics": topics, "rationale": rationale.strip()}


def validate_summary(payload: dict[str, Any]) -> str:
    summary = payload.get("summary")
    if not isinstance(summary, str) or len(summary.strip()) < 10:
        raise ModelOutputError("Summary is missing or too short to be useful.")
    summary = summary.strip()
    word_count = len(summary.split())
    if not 20 <= word_count <= 60:
        raise ModelOutputError(f"Summary must be approximately 40 words (20–60 allowed); received {word_count} words.")
    return summary


def validate_survey(text: str, allowed_ids: set[str], forbidden_names: set[str] | None = None) -> list[str]:
    """Require explicit bracket citations, reject unknown IDs and ungrounded names."""
    citations = re.findall(r"\[([A-Za-z0-9_.:-]+)\]", text or "")
    if not citations:
        raise ModelOutputError("Survey contains no [paper_id] citations.")
    unknown = sorted(set(citations) - allowed_ids)
    if unknown:
        raise ModelOutputError("Survey cited paper_id(s) absent from the uploaded dataset: " + ", ".join(unknown))
    # The prompt contains only records with title, year, venue, abstract, keywords and IDs.
    # Author names are never supplied; reject common author-style claims where not in supplied metadata.
    if forbidden_names:
        text_folded = text.casefold()
        unsupported = sorted(name for name in forbidden_names if name.casefold() in text_folded)
        if unsupported:
            raise ModelOutputError("Survey mentioned author name(s) absent from the uploaded dataset.")
    return list(dict.fromkeys(citations))
