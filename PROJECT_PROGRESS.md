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
- Added a built-in questionnaire catalog fallback and made persistence optional.
- Added optional Tesseract OCR with explicit scanned-page fallback notes.
- Added DNS and private-address SSRF protections for external scraping.
- Added resilient provider-error handling for optional Gemini research.
- Added configurable organization-reviewed emission factors with required provenance.
- Added optional OIDC authentication gate that activates only when Streamlit secrets are configured.
- Added SQLite backup support, CI test workflow and AppTest UI initialization coverage.
- Added Docker and Docker Compose deployment assets.
- Added a secrets template and an emission-factor JSON example; the example is a draft and must not be used as official data.
- Added a source registry linking SEBI BRSR, GRI, IFRS S2, ESRS and GHG Protocol reference pages.
- Added allowed-company filtering for company-separated evidence and GHG history.
- Installed and verified Tesseract OCR.
- Built and ran the Docker image through Docker Compose on port 18501; container health returned `ok`.
- Redesigned the Streamlit frontend into eight enterprise SaaS pages using native navigation.
- Added actual database-backed overview KPIs, emissions trends, workflow activity and compliance views.
- Reduced page-heading prominence from oversized titles to enterprise headers.
- Added a 20 MB per-file upload limit consistent with application validation.
- Set the sidebar to open by default and verified the Document Intelligence page in a browser.
- Fixed persistence semantics: disabling result persistence also prevents GHG writes.
- Fixed web scraping so blocked, failed and unsupported pages do not count as successful sources.
- Added real PDF browser-upload verification and a no-persistence GHG test.
- Changed single-year emissions trends to bar charts to avoid one-year Vega scale warnings.
- Clamped verified evidence totals so they cannot exceed extracted metric totals.
- Persisted verification status in evidence records and avoided stale workflow state across company/year changes.
- Added persisted compliance, agent execution, report and workflow history loading across pages.
- Added dynamic agent registry schemas and tools.
- Added custom JSON/CSV questionnaire catalog support.
- Added ground-truth benchmark and 10-document stress tests.
- Added workflow checkpoints and human approval audit records.
- Added submission documentation and architecture documentation.
- Made Gemini AI extraction opt-in instead of the default to prevent slow external calls after upload.
- Limited optional AI extraction to 8 pages and 4,000 characters per page.
- Verified the real sample PDF completes in approximately 0.07 seconds with AI disabled.

## Remaining external gates

- Replace draft or demonstration factors only after organization and source review.
- Complete authoritative framework mapping review against source documents.
- Configure live OIDC credentials for production authentication.
- Obtain and test real authorized PDF, Excel and Word documents.
- Run independent browser, security, legal and compliance review before claiming certification.

## Verification evidence

- `python -m compileall -q app.py agents engines tests` passes.
- `python -m pytest -q tests/test_workflow_core.py` passes: 5 tests.
- `python -m pytest -q` passes: 17 maintained tests across workflow, extraction, OCR, RAG, GHG, SSRF and UI initialization.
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
