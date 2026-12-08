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

To use organization-reviewed factors, set `ESG_EMISSION_FACTORS_JSON` to a JSON file
path. Every factor entry must include `activity`, `factor`, `activity_unit`,
`factor_unit`, `factor_basis`, `country`, `year`, `source`, and `version`.
The bundled factors are demonstrations only and must not be used for official
corporate reporting.

Scanned PDFs use optional OCR. Install the Tesseract system executable and
ensure `tesseract` is on `PATH`; the Python OCR package is included in
`requirements.txt`. If Tesseract is unavailable, scanned pages are retained
with an explicit OCR-required note rather than silently producing text.

## Database backup

Create a consistent SQLite backup with:

```bash
python - <<'PY'
from engines.database_backup import backup_database
print(backup_database())
PY
```

## Optional authentication

To enable Streamlit OIDC authentication, configure a valid `[auth]` section in
deployment secrets (never commit `.streamlit/secrets.toml`). The application
will require sign-in only when that configuration is present. Without `[auth]`,
the app remains usable for local development.

## Docker deployment and GitHub Actions validation

The GitHub Actions workflow runs the test suite, builds the Docker image, starts
the container on the runner, and checks Streamlit's health endpoint after each
push or pull request. The runner is temporary: this verifies the image but does
not keep the application online or create a public deployment.

For local use, Docker Compose is optional:

```bash
docker compose up --build
```

Open `http://localhost:18501`. Configure `GEMINI_API_KEY`,
`ESG_EMISSION_FACTORS_JSON`, and OIDC deployment secrets outside source control.
The Docker volume persists the SQLite database under `/data`.

To keep the app publicly available after CI finishes, deploy the image to a
hosting service or cloud VM and configure its secrets and persistent storage.

### Free Render demo deployment

The root `render.yaml` defines a free Docker web service in Singapore. Create a
Blueprint in Render and connect this GitHub repository. The service requires
Google OIDC authentication and fails closed until its secret file is configured.
The free plan has an ephemeral filesystem: SQLite data can be lost when Render
restarts or replaces the service, and free services may spin down when idle.

After Render creates the service and assigns its `onrender.com` URL:

1. In Google Cloud, create an OAuth client and add
   `https://YOUR-SERVICE.onrender.com/oauth2callback` as an authorized redirect URI.
2. In Render, add a secret file named `streamlit.toml` with:

   ```toml
   [auth]
   redirect_uri = "https://YOUR-SERVICE.onrender.com/oauth2callback"
   cookie_secret = "a-long-random-secret"
   client_id = "your-google-client-id"
   client_secret = "your-google-client-secret"
   server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
   ```

   Render makes this file available at `/etc/secrets/streamlit.toml`; the Docker
   entrypoint copies it into Streamlit's secrets directory at startup. Never
   commit real OAuth credentials.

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

## Architecture

```mermaid
flowchart LR
    U[PDF / Excel / Word] --> D[Document Extraction]
    D --> I[ESG Metric Identification]
    I --> Q[Questionnaire Mapping]
    D --> R[Hybrid RAG]
    Q --> V[Evidence Verification]
    R --> V
    V --> C[Calculation Guardrails]
    C --> A[Compliance Engine]
    A --> P[PDF and CSV Reports]
    O[Orchestrator] --> D
    O --> C
    O --> P
```

## Accuracy Benchmarks

Run the fictional demo benchmark:

```bash
.venv/bin/python - <<'PY'
from engines.accuracy_benchmarks import load_and_evaluate_benchmark
print(load_and_evaluate_benchmark("benchmarks/demo_ground_truth.json"))
PY
```

The demo ground-truth file proves the benchmark path only; it must not be
reported as real platform accuracy. Run authorized real or public-source
documents through a ground-truth set before publishing extraction or auto-fill
scores.

## Database Schema

SQLite stores evidence, GHG calculations, workflow runs, agent executions,
compliance results, generated reports, workflow checkpoints and human approvals.
Use `ESG_DATABASE_PATH` to select a database for tests or deployment.

## Submission and External Evidence

The repository includes a Docker deployment, CI workflow, OCR support,
questionnaire catalog upload, dynamic agent registry, ground-truth benchmark
runner and approval audit trail. The following remain external deliverables:

- a recorded demo video,
- a public GitHub remote,
- a publicly reachable cloud deployment,
- authoritative factor and framework review,
- real-document ground-truth accuracy scores,
- independent security/legal/compliance review.
