from copy import deepcopy


AGENT_REGISTRY = {
    "orchestrator": {
        "name": "Orchestrator",
        "status": "Registered",
        "input_schema": {"company": "string", "reporting_year": "string", "files": "array"},
        "output_schema": {"workflow_id": "string", "workflow_status": "string", "outputs": "object"},
        "tools": ["planner", "audit_store", "task_dispatch"],
    },
    "planner": {
        "name": "Planner",
        "status": "Registered",
        "input_schema": {"workflow_context": "object"},
        "output_schema": {"tasks": "array"},
        "tools": ["dependency_ordering"],
    },
    "research": {
        "name": "Research",
        "status": "Registered",
        "input_schema": {"research_question": "string"},
        "output_schema": {"answer": "string", "sources": "array"},
        "tools": ["gemini_google_search"],
    },
    "web_search": {
        "name": "Web Search",
        "status": "Registered",
        "input_schema": {"query": "string", "max_results": "integer"},
        "output_schema": {"results": "array"},
        "tools": ["ddgs"],
    },
    "web_scraping": {
        "name": "Web Scraping",
        "status": "Registered",
        "input_schema": {"urls": "array"},
        "output_schema": {"scraped_pages": "array"},
        "tools": ["requests", "robots_txt", "beautifulsoup", "pymupdf"],
    },
    "document_extraction": {
        "name": "Document Extraction",
        "status": "Registered",
        "input_schema": {"files": "array"},
        "output_schema": {"pages": "array", "documents": "array"},
        "tools": ["pymupdf", "openpyxl", "python-docx", "tesseract"],
    },
    "esg_mapping": {
        "name": "ESG Mapping",
        "status": "Registered",
        "input_schema": {"metrics": "array", "questionnaire": "object"},
        "output_schema": {"brsr": "array", "framework_crosswalk": "array"},
        "tools": ["brsr_mapper", "questionnaire_engine", "framework_crosswalk"],
    },
    "rag": {
        "name": "RAG",
        "status": "Registered",
        "input_schema": {"query": "string", "sources": "array"},
        "output_schema": {"results": "array"},
        "tools": ["tfidf", "keyword_matching", "chunking"],
    },
    "calculation": {
        "name": "Calculation",
        "status": "Registered",
        "input_schema": {"metrics": "array", "reporting_year": "string"},
        "output_schema": {"calculation_results": "array", "aggregation": "object"},
        "tools": ["unit_converter", "emission_factor_registry", "ghg_engine"],
    },
    "compliance": {
        "name": "Compliance",
        "status": "Registered",
        "input_schema": {"metrics": "array", "reporting_year": "string"},
        "output_schema": {"results": "array"},
        "tools": ["compliance_checker", "period_normalizer"],
    },
    "evidence_verification": {
        "name": "Evidence Verification",
        "status": "Registered",
        "input_schema": {"metrics": "array", "source_pages": "array"},
        "output_schema": {"verification": "object", "quality": "object"},
        "tools": ["exact_evidence_check", "numeric_check", "unit_check"],
    },
    "report_generation": {
        "name": "Report Generation",
        "status": "Registered",
        "input_schema": {"workflow_outputs": "object"},
        "output_schema": {"pdf_bytes": "bytes"},
        "tools": ["reportlab"],
    },
}


def get_agent_registry():
    return deepcopy(AGENT_REGISTRY)
