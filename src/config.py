"""Application configuration and default taxonomy."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
PROMPT_DIR = ROOT / "prompts"
load_dotenv(ROOT / ".env")

DEFAULT_MODEL = "llama-3.3-70b-versatile"
MODEL = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
DEFAULT_TAXONOMY = [
    "Artificial Intelligence", "Machine Learning", "Deep Learning",
    "Natural Language Processing", "Computer Vision", "Cybersecurity",
    "Data Science", "Cloud Computing", "Robotics",
    "Human-Computer Interaction",
]
REQUIRED_COLUMNS = ["paper_id", "title", "year", "venue", "abstract", "keywords"]
MAX_ABSTRACT_CHARS = 12000
MAX_CLASSIFICATION_BATCH = 8
MAX_SURVEY_SOURCES = 20


def read_prompt(name: str) -> str:
    """Read a centralized prompt template shipped with the app."""
    path = PROMPT_DIR / name
    return path.read_text(encoding="utf-8")
