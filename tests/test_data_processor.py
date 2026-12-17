import pandas as pd
import pytest

from src.data_processor import DatasetValidationError, load_dataset, topic_counts, topic_year_counts, venue_counts, year_counts


VALID = "paper_id,title,year,venue,abstract,keywords\nA1,Paper A,2022,Venue X,An abstract long enough for classification,ml\nA2,Paper B,2023,Venue Y,Another abstract long enough for classification,\n"


def test_valid_csv_upload_and_blank_keywords():
    frame = load_dataset(VALID.encode())
    assert len(frame) == 2
    assert frame.loc[1, "keywords"] == ""
    assert frame.paper_id.is_unique


def test_empty_csv_is_clear_error():
    with pytest.raises(DatasetValidationError, match="empty"):
        load_dataset(b"")


def test_headers_without_records_are_clear_error():
    with pytest.raises(DatasetValidationError, match="no paper rows"):
        load_dataset(b"paper_id,title,year,venue,abstract,keywords\n")


def test_missing_required_column():
    with pytest.raises(DatasetValidationError, match="Missing required column.*keywords"):
        load_dataset(b"paper_id,title,year,venue,abstract\nA,Title,2020,V,Abstract\n")


def test_duplicate_paper_ids_rejected():
    with pytest.raises(DatasetValidationError, match="Duplicate paper_id"):
        load_dataset(VALID.replace("A2,Paper B", "A1,Paper B").encode())


def test_missing_abstract_rejected():
    with pytest.raises(DatasetValidationError, match="Missing abstract"):
        load_dataset(b"paper_id,title,year,venue,abstract,keywords\nA,Title,2020,V,,kw\n")


def test_blank_paper_id_rejected():
    with pytest.raises(DatasetValidationError, match="IDs cannot be blank"):
        load_dataset(b"paper_id,title,year,venue,abstract,keywords\n ,Title,2020,V,An abstract,kw\n")


def test_malformed_paper_id_rejected():
    with pytest.raises(DatasetValidationError, match="Invalid paper_id"):
        load_dataset(b"paper_id,title,year,venue,abstract,keywords\nBAD ID,Title,2020,V,An abstract,kw\n")


def test_invalid_year_rejected():
    with pytest.raises(DatasetValidationError, match="whole number"):
        load_dataset(b"paper_id,title,year,venue,abstract,keywords\nA,Title,20xx,V,An abstract,kw\n")


def test_malformed_csv_rejected():
    with pytest.raises(DatasetValidationError):
        load_dataset(b'paper_id,title,year,venue,abstract,keywords\nA,"unfinished,2020,V,Abstract,kw\n')


def test_pandas_aggregations_are_deterministic():
    frame = load_dataset(VALID.encode())
    assert year_counts(frame).to_dict("records") == [{"year": 2022, "papers": 1}, {"year": 2023, "papers": 1}]
    assert venue_counts(frame).papers.sum() == 2


def test_topic_counts_deduplicate_repeated_tags_and_trend():
    frame = pd.DataFrame({"paper_id": ["A", "B"], "year": [2022, 2022], "topics": [["AI", "AI"], ["AI", "NLP"]]})
    assert topic_counts(frame).set_index("topic").papers.to_dict() == {"AI": 2, "NLP": 1}
    assert topic_year_counts(frame).papers.sum() == 3
