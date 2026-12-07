# ESG Sustainability Intelligence Platform

A Streamlit application that extracts ESG disclosures, maps evidence to preliminary BRSR indicators, verifies source passages, calculates eligible GHG activities and generates downloadable reports.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Copy `.env.example` to `.env` and set `GEMINI_API_KEY` only if Gemini extraction is required. The deterministic workflow remains available without an API key.

## Features

- Multiple PDF, XLSX and DOCX uploads.
- Page, sheet and section source references.
- Structured ESG metric extraction.
- Preliminary BRSR mapping and reporting-period checks.
- TF-IDF and keyword evidence retrieval.
- Evidence verification and conflict detection.
- Scope 1 and Scope 2 calculations for supported activity data.
- SQLite evidence and GHG histories.
- PDF and CSV exports.

## Limitations

This prototype does not independently certify regulatory compliance. Extraction is partially rule-based and requires human review. AI extraction is optional. Demonstration factors must not be represented as official government factors. Scanned PDF OCR, complete BRSR coverage and complete Scope 3 coverage are not guaranteed.
