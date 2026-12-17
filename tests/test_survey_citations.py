import json
import pandas as pd
import pytest

from src import survey_generator
from src.validators import ModelOutputError


def papers():
    return [
        {"paper_id": "R1", "title": "Study of text models", "year": 2022, "venue": "Venue A", "abstract": "The study evaluates text models.", "keywords": "NLP"},
        {"paper_id": "R2", "title": "Language systems review", "year": 2023, "venue": "Venue B", "abstract": "The review discusses language systems.", "keywords": "NLP"},
    ]


def test_valid_survey_citations_are_returned(monkeypatch):
    monkeypatch.setattr(survey_generator, "complete", lambda *args, **kwargs: json.dumps({"survey": "The sources examine text systems from complementary perspectives [R1] [R2]."}))
    text, citations = survey_generator.generate_survey(object(), "mock", papers(), ["NLP"])
    assert citations == ["R1", "R2"] and "[R1]" in text


def test_fabricated_survey_id_is_retried_then_rejected(monkeypatch):
    responses = iter([
        '{"survey":"An unsupported claim appears in a fabricated study [MADE-UP]."}',
        '{"survey":"An unsupported claim appears in another invented source [NOPE]."}',
    ])
    monkeypatch.setattr(survey_generator, "complete", lambda *args, **kwargs: next(responses))
    with pytest.raises(ModelOutputError, match="rejected after one correction"):
        survey_generator.generate_survey(object(), "mock", papers(), ["NLP"])


def test_insufficient_source_material_does_not_call_groq(monkeypatch):
    monkeypatch.setattr(survey_generator, "complete", lambda *args, **kwargs: pytest.fail("API should not be called"))
    with pytest.raises(ModelOutputError, match="Insufficient source material"):
        survey_generator.generate_survey(object(), "mock", papers()[:1], ["NLP"])


def test_only_papers_matching_selected_tag_are_sent():
    frame = pd.DataFrame({"paper_id": ["R1", "R2", "R3"], "title": ["A", "B", "C"], "year": [2022,2023,2024],
                          "venue": ["V","V","V"], "abstract": ["abstract 1","abstract 2","abstract 3"], "keywords": ["","","" ]})
    records = {"R1": {"topics": ["NLP"]}, "R2": {"topics": ["Vision"]}, "R3": {"topics": ["NLP", "Vision"]}}
    selected = survey_generator.relevant_papers(frame, ["NLP"], records)
    assert [item["paper_id"] for item in selected] == ["R1", "R3"]


def test_doi_and_author_style_attribution_rejected():
    with pytest.raises(ModelOutputError, match="DOI"):
        survey_generator.validate_survey_text("Finding [R1] DOI: 10.1234/fake", papers())
    with pytest.raises(ModelOutputError, match="author-style"):
        survey_generator.validate_survey_text("Smith et al. report a result [R1].", papers())
