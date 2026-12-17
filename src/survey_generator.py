"""Source-bounded literature survey generation and citation validation."""
from __future__ import annotations

import json
import re
from .config import MAX_ABSTRACT_CHARS, MAX_SURVEY_SOURCES, read_prompt
from .groq_client import complete
from .validators import ModelOutputError, parse_json_object, validate_survey


def relevant_papers(frame, selected_topics: list[str], classifications: dict) -> list[dict]:
    selected = set(selected_topics)
    papers = []
    for _, row in frame.iterrows():
        record = classifications.get(str(row["paper_id"]))
        if record and selected.intersection(record.get("topics", [])):
            papers.append({"paper_id": str(row["paper_id"]), "title": str(row["title"]),
                           "year": int(row["year"]), "venue": str(row["venue"]),
                           "abstract": str(row["abstract"])[:MAX_ABSTRACT_CHARS],
                           "keywords": str(row.get("keywords", ""))})
    return papers


def validate_survey_text(text: str, papers: list[dict]) -> list[str]:
    allowed = {p["paper_id"] for p in papers}
    citations = validate_survey(text, allowed)
    if re.search(r"\bdoi\s*[:/]|\b10\.\d{4,9}/\S+", text, re.I):
        raise ModelOutputError("Survey contains a DOI, which is not part of the uploaded source records.")
    if re.search(r"\bet\s+al\.?\b|\b[A-Z][a-z]+\s+\(20\d{2}\)", text):
        raise ModelOutputError("Survey contains author-style attribution; the CSV has no author field to verify it.")
    titles = {p["title"].casefold() for p in papers}
    for quote in re.findall(r'["“]([^"”]{8,160})["”]', text):
        if quote.casefold() not in titles:
            raise ModelOutputError("Survey contains a quoted paper title not present in the supplied dataset.")
    return citations


def generate_survey(client, model: str, papers: list[dict], selected_topics: list[str]) -> tuple[str, list[str]]:
    if len(papers) < 2:
        raise ModelOutputError("Insufficient source material: select topics supported by at least two classified papers.")
    sources = papers[:MAX_SURVEY_SOURCES]
    prompt = read_prompt("literature_survey.txt")
    system = prompt.split("\n--- USER INPUT ---\n", 1)[0]
    user = json.dumps({"selected_topics": selected_topics, "sources": sources}, ensure_ascii=False)
    last_error = None
    for _ in range(2):
        raw = complete(client, model, system, user)
        try:
            payload = parse_json_object(raw)
            paragraph = payload.get("survey")
            if not isinstance(paragraph, str) or len(paragraph.strip()) < 30:
                raise ModelOutputError("Survey paragraph is missing or too short.")
            citations = validate_survey_text(paragraph.strip(), sources)
            return paragraph.strip(), citations
        except ModelOutputError as exc:
            last_error = exc
            user = json.dumps({"selected_topics": selected_topics, "sources": sources,
                               "correction": f"Previous response rejected: {exc}. Produce a corrected response using only supplied records."}, ensure_ascii=False)
    raise ModelOutputError(f"Survey rejected after one correction attempt: {last_error}")
