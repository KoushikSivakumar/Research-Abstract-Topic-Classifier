"""Plain-language summary generation."""
from __future__ import annotations

import json
from .config import MAX_ABSTRACT_CHARS, read_prompt
from .groq_client import complete
from .validators import ModelOutputError, parse_json_object, validate_summary


def summarize_one(client, model: str, paper: dict) -> str:
    abstract = str(paper.get("abstract", "")).strip()
    if len(abstract) < 40:
        return "This abstract is too short to support a reliable plain-language summary. Please consult the original paper."
    prompt = read_prompt("summarization.txt")
    system = prompt.split("\n--- USER INPUT ---\n", 1)[0]
    user = json.dumps({"title": paper["title"], "abstract": abstract[:MAX_ABSTRACT_CHARS]}, ensure_ascii=False)
    raw = complete(client, model, system, user)
    try:
        return validate_summary(parse_json_object(raw))
    except ModelOutputError as exc:
        raise ModelOutputError(f"Summary for {paper['paper_id']} rejected: {exc}") from exc
