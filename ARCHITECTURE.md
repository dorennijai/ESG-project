# ESG Platform Architecture

## Workflow

The Streamlit entrypoint submits uploaded files to `run_esg_workflow`. The orchestrator creates a dependency-aware plan and dispatches real functions for extraction, identification, mapping, RAG, verification, optional research, GHG calculations, compliance and report generation.

## Logical agents

1. Orchestrator: dependency scheduling, status tracking and persistence.
2. Planner: optional and required task planning.
3. Research and web search: optional public-source research.
4. Web scraping: permitted external page retrieval.
5. Document extraction: PDF, XLSX and DOCX parsing.
6. ESG mapping: preliminary framework mapping.
7. RAG: TF-IDF and keyword evidence retrieval.
8. Calculation: deterministic GHG activity preparation and calculation.
9. Compliance: reporting-period-aware evidence coverage.
10. Evidence verification: source passage and value checks.
11. Conflict detection: duplicate, period and unit review.
12. Report generation: evidence-backed PDF and downloadable records.

## Persistence

SQLite stores evidence records, GHG histories, documents, agent executions, compliance results and generated report metadata. Duplicate evidence is prevented with deterministic record identifiers.
