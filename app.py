"""Streamlit dashboard for classifying research abstracts with Groq."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from src.classifier import classify_dataset
from src.config import DEFAULT_MODEL, DEFAULT_TAXONOMY, MODEL
from src.data_processor import (DatasetValidationError, load_dataset, topic_counts,
                                topic_year_counts, venue_counts, year_counts)
from src.groq_client import GroqRequestError, create_client
from src.summarizer import summarize_one
from src.survey_generator import generate_survey, relevant_papers
from src.validators import ModelOutputError

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

st.set_page_config(page_title="Abstract Atlas | Research classifier", page_icon="📚", layout="wide")
st.markdown("""
<style>

.stApp { background: #f7f7f4; color: #1d2925; }
h1, h2, h3 { font-family: 'DM Serif Display', Georgia, serif; letter-spacing: -.02em; }
.block-container { max-width: 1440px; padding-top: 1.8rem; }
[data-testid="stMetric"] { background: white; border: 1px solid #e6e8e2; padding: 1rem 1.1rem; border-radius: 14px; }
div[data-testid="stTabs"] button { font-weight: 600; }
.eyebrow { color: #58756c; font-size: .75rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
</style>
""", unsafe_allow_html=True)


def _api_key() -> str:
    key = os.getenv("GROQ_API_KEY", "").strip()
    try:
        key = key or str(st.secrets.get("GROQ_API_KEY", "")).strip()
    except Exception:
        pass
    return key


def _new_client():
    key = _api_key()
    if not key:
        raise GroqRequestError("Add GROQ_API_KEY to .env locally or Streamlit app Secrets to use AI features.")
    return create_client(key)


def _ingest(frame: pd.DataFrame, source_id: str):
    st.session_state.frame = frame
    st.session_state.source_id = source_id
    st.session_state.classifications = {}
    st.session_state.summaries = {}
    st.session_state.survey_result = None


def _with_topics(frame: pd.DataFrame, records: dict) -> pd.DataFrame:
    result = frame.copy()
    result["topics"] = result.paper_id.astype(str).map(lambda pid: records.get(pid, {}).get("topics", []))
    result["rationale"] = result.paper_id.astype(str).map(lambda pid: records.get(pid, {}).get("rationale", ""))
    result["summary"] = result.paper_id.astype(str).map(lambda pid: st.session_state.get("summaries", {}).get(pid, ""))
    return result


def _classification_is_current(row, records: dict, taxonomy: list[str]) -> bool:
    from src.classifier import _fingerprint
    existing = records.get(str(row["paper_id"]))
    return bool(existing and existing.get("input_fingerprint") == _fingerprint(row.to_dict(), taxonomy))


def _processed_csv(frame: pd.DataFrame, records: dict, summary_map: dict) -> bytes:
    output = _with_topics(frame, records)
    output["topics"] = output.topics.map(lambda tags: " | ".join(tags) if isinstance(tags, list) else "")
    output["summary"] = output.paper_id.astype(str).map(lambda pid: summary_map.get(pid, ""))
    output["rationale"] = output.paper_id.astype(str).map(lambda pid: records.get(pid, {}).get("rationale", ""))
    return output.to_csv(index=False).encode("utf-8")


def _sample():
    path = ROOT / "data" / "paper_abstracts.csv"
    frame = load_dataset(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if st.session_state.get("source_id") != digest:
        _ingest(frame, digest)


st.markdown('<div class="eyebrow">AI-56 · Research workflow</div>', unsafe_allow_html=True)
st.title("Abstract Atlas")
st.caption("Organize a literature review from abstracts you provide. AI outputs are suggestions; inspect the source papers before citing.")

with st.sidebar:
    st.markdown("### Workspace")
    upload = st.file_uploader("Upload a research CSV", type=["csv"], help="Required columns: paper_id, title, year, venue, abstract, keywords")
    if upload is not None:
        raw = upload.getvalue()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != st.session_state.get("source_id"):
            try:
                _ingest(load_dataset(raw), digest)
                st.success("Dataset loaded and validated.")
            except DatasetValidationError as exc:
                st.error(str(exc))
    if st.button("Load synthetic demo dataset", width="stretch"):
        _sample()
        st.success("Synthetic demo dataset loaded.")
    st.divider()
    st.markdown("**Topic taxonomy**")
    tax_input = st.text_area("One tag per line", value="\n".join(st.session_state.get("taxonomy", DEFAULT_TAXONOMY)), height=210,
                             help="Edit labels before classifying. Each abstract receives 1–3 tags from this list.")
    taxonomy = list(dict.fromkeys(line.strip() for line in tax_input.splitlines() if line.strip()))
    if len(taxonomy) < 2:
        st.warning("Add at least two distinct topic tags.")
    st.session_state.taxonomy = taxonomy
    st.divider()
    key_ready = bool(_api_key())
    st.caption(f"Groq: {'Configured' if key_ready else 'API key needed'}")
    st.caption(f"Model: `{os.getenv('GROQ_MODEL', MODEL)}`")

if "frame" not in st.session_state:
    try:
        _sample()
    except Exception:
        pass

if "frame" not in st.session_state:
    st.info("Upload a CSV or load the synthetic sample to begin. Your CSV needs these columns: " + ", ".join(["paper_id", "title", "year", "venue", "abstract", "keywords"]) + ".")
    st.stop()

frame = st.session_state.frame.copy()
classifications = st.session_state.classifications
summaries = st.session_state.summaries

tabs = st.tabs(["Overview", "Dataset", "Classification", "Research Explorer", "Literature Survey"])

with tabs[0]:
    st.subheader("Collection overview")
    classified = len(set(frame.paper_id.astype(str)) & set(classifications))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Papers", f"{len(frame):,}")
    c2.metric("Classified", f"{classified:,}")
    c3.metric("Topics", f"{len(topic_counts(_with_topics(frame, classifications))):,}")
    c4.metric("Venues", f"{frame.venue.nunique():,}")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Papers by year")
        st.bar_chart(year_counts(frame).set_index("year"), color="#4F796C", height=280)
    with right:
        st.markdown("#### Papers by venue")
        st.bar_chart(venue_counts(frame).set_index("venue"), color="#A2764E", height=280)
    st.markdown("#### Topic distribution")
    tc = topic_counts(_with_topics(frame, classifications))
    if tc.empty:
        st.info("Classify abstracts to see the topic distribution.")
    else:
        st.bar_chart(tc.set_index("topic"), color="#4F796C", height=320)
    st.caption("The included example records are synthetic; counts and charts are calculated locally with Pandas.")

with tabs[1]:
    st.subheader("Dataset")
    st.write(f"**{len(frame):,} papers** · {frame.year.min()}–{frame.year.max()} · {frame.venue.nunique()} venues")
    st.dataframe(frame, width="stretch", hide_index=True, height=430)
    year_tab, venue_tab = st.columns(2)
    with year_tab:
        st.markdown("**Papers by year**")
        st.dataframe(year_counts(frame), width="stretch", hide_index=True)
    with venue_tab:
        st.markdown("**Papers by venue**")
        st.dataframe(venue_counts(frame), width="stretch", hide_index=True)
    st.download_button("Download current dataset as CSV", frame.to_csv(index=False).encode("utf-8"),
                       file_name="research_papers.csv", mime="text/csv")

with tabs[2]:
    st.subheader("Classify abstracts")
    st.write("Classify missing or changed papers. Existing results are reused when the abstract and taxonomy are unchanged.")
    if not taxonomy or len(taxonomy) < 2:
        st.warning("Enter at least two topic labels in the sidebar.")
    else:
        st.caption(f"Current taxonomy ({len(taxonomy)}): " + " · ".join(taxonomy))
        n_pending = sum(1 for _, row in frame.iterrows() if not _classification_is_current(row, classifications, taxonomy))
        st.caption(f"{n_pending} papers need classification · up to 50 new papers per run · maximum abstract sent per request: 12,000 characters")
        if st.button("Classify pending papers", type="primary", disabled=(n_pending == 0 or len(taxonomy) < 2)):
            try:
                client = _new_client()
                bar = st.progress(0, text="Preparing classification…")
                results, errors = classify_dataset(frame, client, os.getenv("GROQ_MODEL", MODEL), taxonomy,
                                                   classifications, progress=lambda value: bar.progress(value, text=f"Classifying… {int(value*100)}%"),
                                                   max_new_calls=50)
                st.session_state.classifications = results
                st.session_state.survey_result = None
                bar.empty()
                if errors:
                    st.error(f"{len(errors)} paper(s) could not be classified. Successful results were saved.")
                    with st.expander("Processing errors"):
                        st.write("\n".join(errors))
                else:
                    st.success(f"Processed up to 50 new papers; {len(results)} classifications are available. Results are cached for this session.")
                st.rerun()
            except GroqRequestError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Classification could not start: {type(exc).__name__}. Check configuration and retry.")
    if classifications:
        st.markdown("#### Completed classifications")
        view = _with_topics(frame, classifications)
        view["topics"] = view.topics.map(lambda x: " · ".join(x) if isinstance(x, list) else "")
        st.dataframe(view[["paper_id", "title", "year", "venue", "topics"]], width="stretch", hide_index=True)

with tabs[3]:
    st.subheader("Research explorer")
    if not classifications:
        st.info("Classify papers to search and filter the collection.")
    else:
        explorer = _with_topics(frame, classifications)
        all_topics = sorted({topic for tags in explorer.topics if isinstance(tags, list) for topic in tags})
        f1, f2, f3 = st.columns([1, 1, 2])
        with f1:
            chosen = st.multiselect("Topic", all_topics)
        with f2:
            years = st.multiselect("Year", sorted(explorer.year.unique(), reverse=True))
        with f3:
            query = st.text_input("Search title, abstract, venue, or ID")
        filtered = explorer.copy()
        if chosen:
            filtered = filtered[filtered.topics.map(lambda tags: bool(set(chosen) & set(tags)) if isinstance(tags, list) else False)]
        if years:
            filtered = filtered[filtered.year.isin(years)]
        if query.strip():
            mask = filtered[["paper_id", "title", "abstract", "venue"]].astype(str).agg(" ".join, axis=1).str.contains(query.strip(), case=False, regex=False)
            filtered = filtered[mask]
        st.caption(f"Showing {len(filtered)} of {len(explorer)} classified papers")
        table = filtered[["paper_id", "title", "year", "venue", "topics"]].copy()
        table["topics"] = table.topics.map(lambda tags: " · ".join(tags))
        st.dataframe(table, width="stretch", hide_index=True, height=320)
        trend = topic_year_counts(filtered)
        if not trend.empty:
            st.markdown("#### Topic trend by publication year")
            fig = px.line(trend, x="year", y="papers", color="topic", markers=True,
                          color_discrete_sequence=px.colors.qualitative.Safe)
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", margin=dict(l=10,r=10,t=15,b=10), legend_title_text="Topic")
            st.plotly_chart(fig, width="stretch")
        for _, row in filtered.iterrows():
            with st.expander(f"{row.title} · {row.paper_id} ({row.year})"):
                st.markdown(f"**Venue:** {row.venue}  \n**Topics:** {' · '.join(row.topics)}")
                st.markdown("**Plain-language summary**")
                if row.paper_id in summaries:
                    st.write(summaries[row.paper_id])
                else:
                    if st.button("Generate ~40-word summary", key=f"sum_{row.paper_id}"):
                        try:
                            summary = summarize_one(_new_client(), os.getenv("GROQ_MODEL", MODEL), row.to_dict())
                            st.session_state.summaries[row.paper_id] = summary
                            st.rerun()
                        except (GroqRequestError, ModelOutputError) as exc:
                            st.error(str(exc))
                st.markdown("**Original abstract**")
                st.write(row.abstract)
                st.caption(f"Keywords: {row.keywords or 'Not supplied'}")
        st.download_button("Download processed dataset", _processed_csv(frame, classifications, summaries),
                           file_name="classified_research_papers.csv", mime="text/csv")

with tabs[4]:
    st.subheader("Literature survey")
    if not classifications:
        st.info("Classify the dataset before generating a survey.")
    else:
        tag_options = sorted({tag for result in classifications.values() for tag in result.get("topics", [])})
        selected_topics = st.multiselect("Select one or more topic tags", tag_options, key="survey_topics")
        relevant = relevant_papers(frame, selected_topics, classifications) if selected_topics else []
        st.caption(f"{len(relevant)} matching source papers will be considered; at most 20 are sent to Groq per request.")
        if st.button("Generate citation-checked paragraph", type="primary", disabled=not selected_topics):
            try:
                paragraph, cited = generate_survey(_new_client(), os.getenv("GROQ_MODEL", MODEL), relevant, selected_topics)
                st.session_state.survey_result = {"paragraph": paragraph, "citations": cited,
                                                  "topics": sorted(selected_topics)}
            except (GroqRequestError, ModelOutputError) as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Survey generation failed: {type(exc).__name__}. Check configuration and retry.")
        result = st.session_state.get("survey_result")
        if result and result.get("topics") == sorted(selected_topics):
            st.markdown("#### Draft")
            st.info(result["paragraph"])
            st.markdown("**Validated citations**")
            source_rows = frame[frame.paper_id.astype(str).isin(result["citations"])][["paper_id", "title", "year", "venue"]]
            st.dataframe(source_rows, width="stretch", hide_index=True)
            st.caption("Check every claim against the original papers before using this draft in academic work.")



