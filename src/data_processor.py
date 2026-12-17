"""CSV parsing, validation, and deterministic Pandas analytics."""
from __future__ import annotations

from io import BytesIO
import re
import pandas as pd

from .config import REQUIRED_COLUMNS


class DatasetValidationError(ValueError):
    """A user-correctable dataset problem."""


def load_dataset(source) -> pd.DataFrame:
    """Load and validate a CSV path, bytes object, or file-like object."""
    try:
        if isinstance(source, bytes):
            frame = pd.read_csv(BytesIO(source), dtype={"paper_id": "string"})
        else:
            if hasattr(source, "seek"):
                source.seek(0)
            frame = pd.read_csv(source, dtype={"paper_id": "string"})
    except pd.errors.EmptyDataError as exc:
        raise DatasetValidationError("The CSV is empty. Add a header row and paper records.") from exc
    except (pd.errors.ParserError, UnicodeDecodeError, ValueError) as exc:
        raise DatasetValidationError(f"Could not read this CSV: {exc}") from exc
    if frame.empty:
        raise DatasetValidationError("The CSV has headers but no paper rows.")
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise DatasetValidationError(
            "Missing required column(s): " + ", ".join(missing) +
            ". Required names: " + ", ".join(REQUIRED_COLUMNS) + "."
        )
    frame = frame[REQUIRED_COLUMNS].copy()
    frame["paper_id"] = frame["paper_id"].fillna("").astype(str).str.strip()
    if frame["paper_id"].eq("").any():
        rows = (frame.index[frame["paper_id"].eq("")] + 2).tolist()[:10]
        raise DatasetValidationError(f"Missing paper_id in CSV row(s): {rows}. IDs cannot be blank.")
    invalid_ids = ~frame["paper_id"].str.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
    if invalid_ids.any():
        examples = frame.loc[invalid_ids, "paper_id"].head(5).tolist()
        rows = (frame.index[invalid_ids] + 2).tolist()[:10]
        raise DatasetValidationError(
            f"Invalid paper_id in CSV row(s) {rows}: {examples}. Use 1–64 letters, digits, dots, underscores, colons, or hyphens; begin with a letter or digit."
        )
    duplicate_mask = frame["paper_id"].duplicated(keep=False)
    if duplicate_mask.any():
        ids = frame.loc[duplicate_mask, "paper_id"].drop_duplicates().tolist()[:10]
        raise DatasetValidationError(f"Duplicate paper_id value(s): {', '.join(ids)}. IDs must be unique.")
    for column in ["title", "venue", "abstract"]:
        frame[column] = frame[column].astype("string").fillna("").astype(str).str.strip()
        if frame[column].eq("").any():
            rows = (frame.index[frame[column].eq("")] + 2).tolist()[:10]
            raise DatasetValidationError(f"Missing {column} in CSV row(s): {rows}.")
    frame["keywords"] = frame["keywords"].fillna("").astype(str).str.strip()
    year = pd.to_numeric(frame["year"], errors="coerce")
    if year.isna().any() or (year % 1 != 0).any():
        rows = (frame.index[year.isna() | (year % 1 != 0)] + 2).tolist()[:10]
        raise DatasetValidationError(f"Publication year must be a whole number; check CSV row(s): {rows}.")
    frame["year"] = year.astype("int64")
    return frame.reset_index(drop=True)


def year_counts(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.groupby("year", as_index=False).size().rename(columns={"size": "papers"}).sort_values("year")


def venue_counts(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.groupby("venue", as_index=False).size().rename(columns={"size": "papers"}).sort_values("papers", ascending=False)


def topic_counts(frame: pd.DataFrame) -> pd.DataFrame:
    if "topics" not in frame or frame.empty:
        return pd.DataFrame(columns=["topic", "papers"])
    exploded = frame[["paper_id", "topics"]].explode("topics").dropna(subset=["topics"])
    if exploded.empty:
        return pd.DataFrame(columns=["topic", "papers"])
    return (exploded.drop_duplicates(["paper_id", "topics"]).groupby("topics").size()
            .rename_axis("topic").reset_index(name="papers").sort_values("papers", ascending=False))


def topic_year_counts(frame: pd.DataFrame) -> pd.DataFrame:
    if "topics" not in frame or frame.empty:
        return pd.DataFrame(columns=["year", "topic", "papers"])
    exploded = frame[["year", "paper_id", "topics"]].explode("topics").dropna(subset=["topics"])
    return (exploded.drop_duplicates(["year", "paper_id", "topics"])
            .groupby(["year", "topics"]).size().rename_axis(["year", "topic"])
            .reset_index(name="papers"))
