import json
from unittest.mock import Mock

import pandas as pd
import pytest
import httpx
from groq import APIConnectionError

from src import classifier, summarizer
from src.groq_client import GroqRequestError, complete
from src.validators import ModelOutputError


TAXONOMY = ["Artificial Intelligence", "Machine Learning", "Natural Language Processing"]
PAPER = {"paper_id": "T1", "title": "Text classification", "keywords": "language", "abstract": "A sufficiently detailed abstract about machine learning and text classification methods."}


def test_normal_abstract_classification_uses_mocked_groq(monkeypatch):
    monkeypatch.setattr(classifier, "complete", lambda *args, **kwargs: json.dumps({"topics": ["Machine Learning"], "rationale": "The abstract describes a learning method."}))
    result = classifier.classify_one(object(), "mock-model", PAPER, TAXONOMY)
    assert result["topics"] == ["Machine Learning"]
    assert result["input_fingerprint"]


def test_out_of_taxonomy_mock_response_is_rejected(monkeypatch):
    monkeypatch.setattr(classifier, "complete", lambda *args, **kwargs: '{"topics":["Astrology"],"rationale":"No evidence."}')
    with pytest.raises(ModelOutputError, match="outside"):
        classifier.classify_one(object(), "mock-model", PAPER, TAXONOMY)


def test_very_long_abstract_is_truncated_before_request(monkeypatch):
    captured = {}
    def fake(client, model, system, user, **kwargs):
        captured["user"] = user
        return '{"topics":["Machine Learning"],"rationale":"Learning is discussed."}'
    monkeypatch.setattr(classifier, "complete", fake)
    classifier.classify_one(object(), "mock-model", {**PAPER, "abstract": "x" * 30000}, TAXONOMY)
    assert len(captured["user"]) < 15000
    assert "TRUNCATED" in captured["user"]


def test_short_abstract_summary_is_explicit_without_api_call(monkeypatch):
    monkeypatch.setattr(summarizer, "complete", lambda *args, **kwargs: pytest.fail("API should not be called"))
    result = summarizer.summarize_one(object(), "mock", {**PAPER, "abstract": "Tiny."})
    assert "too short" in result


def test_invalid_summary_response_rejected(monkeypatch):
    monkeypatch.setattr(summarizer, "complete", lambda *args, **kwargs: '{"summary":"bad"}')
    with pytest.raises(ModelOutputError, match="too short"):
        summarizer.summarize_one(object(), "mock", PAPER)


def test_classification_reuses_unchanged_cached_record(monkeypatch):
    first = classifier.classify_one
    record = first
    monkeypatch.setattr(classifier, "classify_one", lambda *args: {"topics": ["Machine Learning"], "rationale": "Evidence.", "input_fingerprint": classifier._fingerprint(PAPER, TAXONOMY)})
    frame = pd.DataFrame([PAPER])
    calls = []
    monkeypatch.setattr(classifier, "classify_one", lambda *args: calls.append(1) or {"topics": ["Machine Learning"], "rationale": "Evidence.", "input_fingerprint": classifier._fingerprint(PAPER, TAXONOMY)})
    result, errors = classifier.classify_dataset(frame, object(), "mock", TAXONOMY, existing={"T1": {"topics": ["Machine Learning"], "rationale": "Evidence.", "input_fingerprint": classifier._fingerprint(PAPER, TAXONOMY)}})
    assert not errors and not calls and result["T1"]["topics"] == ["Machine Learning"]


def test_groq_api_failure_returns_safe_message():
    client = Mock()
    client.chat.completions.create.side_effect = APIConnectionError(message="transport failed", request=httpx.Request("POST", "https://api.groq.com"))
    with pytest.raises(GroqRequestError, match="Could not reach Groq"):
        complete(client, "mock", "system", "user", sleep=lambda _: None)
