# Submission Checklist

## Implemented

- 12 logical agents with real orchestrated task dispatch.
- PDF, Excel and Word extraction.
- Tesseract OCR fallback.
- Rule-based metric extraction with source references.
- Questionnaire JSON/CSV catalog upload and evidence matching.
- TF-IDF plus keyword RAG evidence retrieval.
- Scope 1, Scope 2 and preliminary Scope 3 calculation hooks.
- Reporting-period-aware compliance review.
- Conflict, unit and evidence verification.
- Workflow checkpoints and human approval persistence.
- Dynamic agent registry schemas and tools.
- PDF, CSV and JSON exports.
- Docker, Docker Compose, CI, SQLite backup and optional OIDC.

## Demonstration Data

`benchmarks/demo_ground_truth.json` is clearly fictional and demonstrates the
benchmark format. It must not be presented as measured real-document accuracy.

## Before Submission

1. Add a repository remote and push source, tests and documentation.
2. Record the demo video covering upload, extraction, questionnaire matching,
   GHG calculation, conflict detection, workflow monitoring and failure recovery.
3. Deploy using Docker and configure secrets outside source control.
4. Build a ground-truth dataset from authorized/public source documents.
5. Run stress tests and publish extraction, auto-fill, evidence coverage and
   validation pass-rate results.
6. Obtain authoritative emission factors and framework mapping review.
7. Complete independent security and compliance review.
