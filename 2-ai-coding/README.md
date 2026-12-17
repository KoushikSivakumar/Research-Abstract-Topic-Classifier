# AI coding example and bug fix

## Example code

The citation validator in `src/validators.py` checks every parsed bracket citation against the allowlist of uploaded paper IDs. The following is the core pattern:

```python
citations = re.findall(r"\[([A-Za-z0-9_.:-]+)\]", text or "")
if not citations:
    raise ModelOutputError("Survey contains no [paper_id] citations.")
unknown = sorted(set(citations) - allowed_ids)
if unknown:
    raise ModelOutputError("Survey cited IDs absent from uploaded data: " + ", ".join(unknown))
```

## Bug found and fixed

An early naive design would accept any non-empty model paragraph after asking the model to cite only source records. That leaves a fabricated citation such as `[FAKE-99]` unchecked. The Python validator now extracts citation tokens, requires at least one, and rejects every ID outside the uploaded set. `tests/test_survey_citations.py` verifies both a valid citation and fabricated-ID rejection. This is a deterministic, executed test; it does not establish that every cited claim is semantically supported.
