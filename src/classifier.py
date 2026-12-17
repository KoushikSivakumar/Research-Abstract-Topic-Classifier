"""Topic classification orchestration; reuses completed work by paper ID and inputs."""
from __future__ import annotations

import json
from .config import MAX_ABSTRACT_CHARS, MAX_CLASSIFICATION_BATCH, read_prompt
from .groq_client import GroqRequestError, complete
from .validators import ModelOutputError, parse_json_object, validate_classification


def _safe_abstract(text: str) -> str:
    return text[:MAX_ABSTRACT_CHARS] + (" [TRUNCATED]" if len(text) > MAX_ABSTRACT_CHARS else "")


def classify_one(client, model: str, paper: dict, taxonomy: list[str]) -> dict:
    prompt = read_prompt("classification.txt")
    system = prompt.split("\n--- USER INPUT ---\n", 1)[0]
    user = json.dumps({"taxonomy": taxonomy, "paper": {
        "paper_id": paper["paper_id"], "title": paper["title"],
        "keywords": paper.get("keywords", ""), "abstract": _safe_abstract(paper["abstract"]),
    }}, ensure_ascii=False)
    raw = complete(client, model, system, user)
    try:
        result = validate_classification(parse_json_object(raw), taxonomy)
    except ModelOutputError as exc:
        raise ModelOutputError(f"Classification for {paper['paper_id']} rejected: {exc}") from exc
    result["input_fingerprint"] = _fingerprint(paper, taxonomy)
    return result


def _fingerprint(paper: dict, taxonomy: list[str]) -> str:
    import hashlib
    relevant = "\0".join([str(paper["title"]), str(paper["abstract"]), str(paper.get("keywords", "")), "|".join(taxonomy)])
    return hashlib.sha256(relevant.encode("utf-8")).hexdigest()


def classify_dataset(frame, client, model: str, taxonomy: list[str], existing: dict | None = None,
                     progress=None, max_new_calls: int = 50) -> tuple[dict, list[str]]:
    """Classify only missing or changed abstracts; returns results and per-paper errors."""
    existing = existing or {}
    results, errors = {}, []
    requests = 0
    total = len(frame)
    for start in range(0, total, MAX_CLASSIFICATION_BATCH):
        batch = frame.iloc[start:start + MAX_CLASSIFICATION_BATCH]
        for _, row in batch.iterrows():
            paper = row.to_dict()
            pid = str(paper["paper_id"])
            fingerprint = _fingerprint(paper, taxonomy)
            cached = existing.get(pid)
            if cached and cached.get("input_fingerprint") == fingerprint:
                results[pid] = cached
                continue
            if requests >= max_new_calls:
                continue
            requests += 1
            try:
                results[pid] = classify_one(client, model, paper, taxonomy)
            except (GroqRequestError, ModelOutputError) as exc:
                errors.append(f"{pid}: {exc}")
            except Exception as exc:
                errors.append(f"{pid}: Unexpected {type(exc).__name__}; check configuration and retry.")
            if progress:
                progress(min(len(results) + len(errors), total) / max(total, 1))
    return results, errors
