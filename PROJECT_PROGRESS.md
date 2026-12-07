# Project Progress

## Existing implementation

- Deterministic PDF, XLSX and DOCX text extraction with source locations.
- ESG metric pattern extraction and reporting-period detection.
- BRSR mapping, evidence retrieval, verification and conflict review.
- Scope 1 and Scope 2 GHG preparation and calculation engines.
- SQLite evidence, GHG and workflow audit storage.
- Streamlit dashboard and reportlab PDF report generation.

## Completed in this integration pass

- Replaced the legacy all-in-one app entry with an integrated workflow dashboard.
- Added one run button that calls the real orchestrator and its 12 logical agent paths.
- Added upload type and size validation, session-state workflow results and status views.
- Added tabbed dashboards for documents, metrics, mapping, evidence, GHG, compliance and reports.
- Added download actions for workflow summary, extracted content, metrics, evidence and PDF report.
- Added dependency manifest and environment example.
- Broadened deterministic electricity, water and employee extraction patterns.

## Verification evidence

- `python -m compileall -q app.py agents engines tests` passes.
- `python -m pytest -q tests/test_workflow_core.py` passes: 5 tests.
- Streamlit health endpoint returned `ok`.
- Streamlit agent API loaded the app with `status: "ready"` after correcting the page icon.

## Remaining work

- Improve semantic extraction beyond the existing rule-based patterns.
- Add OCR for scanned PDFs.
- Add a reviewed, traceable emission-factor registry for official factors.
- Expand BRSR mappings and framework crosswalks with current authoritative guidance.
- Add broader automated UI and end-to-end tests.

## Known limitations

- Rule-based extraction can miss paraphrased or complex disclosures.
- AI extraction depends on an optional configured Gemini key.
- Retrieved passages use TF-IDF and keyword matching, not semantic embeddings.
- External research and scraping depend on network access and must respect source restrictions.
- Evidence coverage is not a legal compliance opinion.
- BRSR and GHG outputs require human review and valid source documents.
