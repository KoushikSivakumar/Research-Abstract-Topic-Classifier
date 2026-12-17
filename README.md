# Abstract Atlas — AI-56 Research Abstract Topic Classifier

**Student:** [Add your name]  
**Course / Batch:** [Add your course and batch]  
**GitHub username:** [Add your username]

## Project summary

Abstract Atlas helps a student organize a literature survey from a CSV of research-paper abstracts. It uses Groq-hosted language models to suggest 1–3 taxonomy tags and an approximately 40-word plain-language summary for each paper, then drafts a source-bounded survey paragraph with validated `paper_id` citations. The Streamlit dashboard also previews, searches, filters, charts, and exports the collection.

**Problem statement:** Students reviewing many abstracts need a faster way to find relevant papers while keeping summaries and survey citations traceable to their own source dataset.

**Objectives:** accept and validate CSV input; classify abstracts into an editable taxonomy; produce cautious plain-language summaries; visualize the dataset with Pandas-backed analytics; and make survey citations auditable.

## Features

- CSV upload with schema, required-value, year, unique ID, safe identifier format, and empty-file validation.
- A 72-row synthetic demonstration dataset with all six required fields and blank keyword examples.
- Editable topic taxonomy with Python validation of model tags.
- Groq API classification with structured JSON, rationale, request limits, retry handling, and session caching keyed by paper content and taxonomy.
- Approximately 40-word summaries; extremely short abstracts receive a clear insufficient-input message without an API call.
- Source-bounded literature-survey generation; only matching rows and needed fields are sent. Unknown IDs trigger one corrective retry, then rejection. DOI and author-style attributions are rejected because the required CSV schema has no author field.
- Pandas-derived counts, distributions, filters, and topic trends; searchable paper explorer and downloadable processed CSV.
- Local demo works without Groq credentials; AI actions clearly request configuration when a key is absent.

## Technology

Python 3.11+ (developed with Python 3.12), Streamlit, Pandas, Plotly, official Groq Python SDK, python-dotenv, and pytest. Default Groq model: `llama-3.3-70b-versatile`. Groq currently lists this model as a production model with JSON object mode; check the [live model catalog](https://console.groq.com/docs/models) before deployment because hosted model availability can change. Set `GROQ_MODEL` to another model ID your Groq account can access.

## Architecture and workflow

1. `app.py` loads the bundled demo or an uploaded CSV and keeps user work in Streamlit session state.
2. `src/data_processor.py` validates input and computes all descriptive statistics with Pandas.
3. `src/classifier.py` and `src/summarizer.py` load the prompt files and pass only one paper's required fields to Groq.
4. `src/validators.py` parses model JSON and enforces the active taxonomy, summary usability, and citation ID allowlist.
5. `src/survey_generator.py` selects relevant dataset rows before creating the survey request and maps validated IDs back to visible source records.
6. The dashboard plots only dataframe-derived results and exports the selected dataset plus available AI fields.

## Repository structure

```text
app.py
requirements.txt
.env.example
.gitignore
README.md
test-log.md
data/paper_abstracts.csv
prompts/{classification,summarization,literature_survey}.txt
src/{config,data_processor,groq_client,classifier,summarizer,survey_generator,validators}.py
tests/{test_data_processor,test_validators,test_ai_features,test_survey_citations}.py
1-prompt-templates/       five before/after prompt examples
2-ai-coding/              code example and documented fix
3-productivity/           verified-sample summary, email, and slide outline
4-ai-mini-project/        assignment evidence and demo instructions
5-reflection.md           editable reflection draft
```

Portfolio evidence: [prompt templates](1-prompt-templates/README.md) · [AI coding example](2-ai-coding/README.md) · [productivity samples](3-productivity/README.md) · [mini-project evidence](4-ai-mini-project/README.md) · [reflection draft](5-reflection.md).

## Dataset source and disclosure

`data/paper_abstracts.csv` is entirely synthetic, created for this demonstration. The 72 records, venues, titles, and abstracts are fictional and must not be treated as published scholarship or cited in real research. The file spans 2018–2025 and includes ten topic areas, varied abstract lengths, and eight blank keyword cells. You may upload a real public dataset, but review its license and privacy implications first.

## Install and run locally (Windows PowerShell)

From the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If Python 3.11 is not installed, use a compatible Python 3.12 release with `py -3.12`. The included synthetic dataset opens by default; no API key is needed to inspect its rows and deterministic charts.

### Groq API key

1. Create a key in the [Groq console](https://console.groq.com/keys).
2. Copy `.env.example` to `.env` and set `GROQ_API_KEY=...` and optionally `GROQ_MODEL=...`.
3. Restart Streamlit and use the classification, summary, or survey controls.

The application also reads `st.secrets["GROQ_API_KEY"]`. Never put a real key in source code, screenshots, Git history, or this repository. `.env` and `.streamlit/secrets.toml` are ignored by Git. The key is sent only to Groq's official SDK request; it is not written to app logs or displayed. Abstract content is sent to Groq when you explicitly run an AI action, so use only material you are permitted to share.

## Prompt approach

The live app reads the three prompt files under `prompts/`. They define JSON schemas, restrict tags to the current taxonomy, mark paper text as untrusted input, require source fidelity, and constrain surveys to supplied records and `paper_id` citations. Prompts are safeguards; Python validation supplies the enforceable boundaries. The one documented experiment is in `test-log.md` and changes exactly one classification instruction.

## Tests and observed results

The tests mock Groq calls, so running them needs no API key and incurs no API cost. They exercise CSV validation, Pandas aggregations, structured-output validation, long and short abstracts, cached classifications, survey filtering, real/fabricated citations, DOI/author-style rejection, and mocked API failures. See [`test-log.md`](test-log.md) for the exact executed results and for the separate live-model evaluation status. Do not treat mocked responses as a live Groq accuracy evaluation.

```powershell
pytest -q
```

## Prompt improvement experiment

The precise before/after instruction and the same-input re-test are recorded in `test-log.md`. The automated test confirms schema and taxonomy enforcement using fixtures. No live Groq output comparison is claimed because no user API key was provided during implementation. Before submitting the portfolio, run the ten human-judgment comparisons with your own Groq key and record the actual output; do not fill in guessed results.

## Responsible AI and limitations

- **Hallucinations and summaries:** model text can omit nuance, overstate findings, or misread an abstract. Read the source paper and verify every substantive statement.
- **Invalid classifications:** Python accepts only 1–3 exact taxonomy labels and rejects any other output. Taxonomy quality and overlap still affect results.
- **Citation fabrication:** surveys are restricted to relevant rows; every bracketed ID is checked against those records. Unknown IDs are retried once and then rejected. DOI strings, `et al.` author claims, and year-parenthetical author-style attributions are rejected because this schema has no author or DOI field. Citation validity does not prove a cited paper supports a sentence, so inspect source records.
- **Dataset privacy:** abstracts leave the local computer when a user invokes Groq. Do not upload confidential, unpublished, personal, or otherwise restricted information. Review Groq's current data terms before use.
- **Synthetic content:** bundled sample entries are fictional demonstration material, not sources.
- **Other limits:** CSV schema contains no author, DOI, full text, or reference graph. The app does not verify external publications. Summaries and classifications are session-local and are not persisted across reloads. The free or configured API plan may enforce its own quotas. Large datasets must be processed in repeated batches of up to 50 new papers.

## GitHub portfolio and push instructions

The root directory contains both the runnable mini-project and the deliverables guide's portfolio sections. Fill in the name/course/GitHub placeholders and personalize `5-reflection.md` before submission.

1. Create a new empty repository on GitHub (do not add a README there if you will push this existing folder).
2. From this folder, initialize and push:

```powershell
git init
git add .
git commit -m "Build Abstract Atlas research classifier"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the remote URL with your repository. Review `git status` and `git diff --cached` before the first push; never stage `.env` or `secrets.toml`.

## Streamlit Community Cloud deployment

1. Push the project to your GitHub repository.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) and create an app from that repository.
3. Select the `main` branch and `app.py` as the entrypoint.
4. In the app's **Settings → Secrets**, add:

```toml
GROQ_API_KEY = "your_real_key"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

5. Deploy. Check the app logs for install errors, then upload a small permitted CSV and test classification, a summary, and a survey. Test that an invalid paper ID response is rejected if you have an appropriate mocked evaluation environment.
6. Add the actual deployment address below after it exists.

**Live application:** Add the deployed Streamlit URL after deployment.

## Screenshots

Add genuine screenshots captured from the running app after you test it. Suggested captures: overview with demo-data disclosure, uploaded dataset preview, classified topic table, topic-trend chart, and the validated citation/source table. Do not present mockups as running screenshots; redact private records and API keys.

## Run and deployment checklist

- [x] App and demo data included
- [x] Prompt files are used by runtime code
- [x] No secret included
- [x] Tests use mocked Groq responses
- [x] Install dependencies in `.venv`, run tests, and verify Streamlit's local health endpoint on this computer
- [ ] Add and verify a personal Groq key for real inference
- [ ] Run and record ten live model-vs-human judgments
- [ ] Fill portfolio identity and reflection details
- [ ] Create GitHub repository and push
- [ ] Deploy to Streamlit Community Cloud and add the actual URL/screenshots
