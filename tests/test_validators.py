import pytest

from src.validators import (ModelOutputError, parse_json_object, validate_classification,
                            validate_summary, validate_survey)


def test_classification_accepts_taxonomy_labels():
    assert validate_classification({"topics": ["AI"], "rationale": "The abstract describes reasoning."}, ["AI"])['topics'] == ["AI"]


def test_classification_rejects_outside_taxonomy():
    with pytest.raises(ModelOutputError, match="outside"):
        validate_classification({"topics": ["Astrology"], "rationale": "Reason."}, ["AI"])


def test_classification_requires_one_to_three_unique_tags():
    with pytest.raises(ModelOutputError, match="1 to 3"):
        validate_classification({"topics": [], "rationale": "Reason."}, ["AI"])
    with pytest.raises(ModelOutputError, match="duplicate"):
        validate_classification({"topics": ["AI", "AI"], "rationale": "Reason."}, ["AI"])


def test_json_parser_accepts_fenced_json_and_rejects_invalid():
    assert parse_json_object('```json\n{"ok": true}\n```') == {"ok": True}
    with pytest.raises(ModelOutputError, match="valid JSON"):
        parse_json_object("not json")


def test_summary_must_be_usable():
    valid = "This summary describes the research purpose and approach in plain language. It stays close to the supplied abstract and avoids unsupported claims or invented numerical findings for readers."
    assert validate_summary({"summary": valid}).startswith("This")
    with pytest.raises(ModelOutputError, match="too short"):
        validate_summary({"summary": "no"})


def test_survey_accepts_real_dataset_citation():
    assert validate_survey("The method is described [SYN-001].", {"SYN-001"}) == ["SYN-001"]


def test_survey_rejects_fabricated_paper_id():
    with pytest.raises(ModelOutputError, match="absent from the uploaded dataset"):
        validate_survey("An unsupported result [FABRICATED-9].", {"SYN-001"})


def test_survey_requires_explicit_id_citation():
    with pytest.raises(ModelOutputError, match=r"no \[paper_id\]"):
        validate_survey("The studies discuss this topic.", {"SYN-001"})
