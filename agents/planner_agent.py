from datetime import datetime, timezone


def create_esg_execution_plan(
    has_documents=True,
    has_web_research=False,
    has_urls=False,
    include_calculations=True,
    include_ai=True,
    include_questionnaire=True
):
    """
    Create an execution plan for the ESG intelligence workflow.

    The planner decides which agents should run.
    It does not execute the agents.
    """

    tasks = []

    def add_task(
        task_id,
        agent,
        description,
        depends_on=None,
        required=True
    ):
        tasks.append({
            "task_id": task_id,
            "agent": agent,
            "description": description,
            "depends_on": depends_on or [],
            "required": required,
            "status": "Pending"
        })

    if has_documents:
        add_task(
            "document_extraction",
            "Document Extraction Agent",
            "Extract text from uploaded PDF, Excel and Word documents"
        )

        add_task(
            "esg_identification",
            "Document Extraction Agent",
            "Identify ESG indicator evidence and page references",
            ["document_extraction"]
        )

        add_task(
            "structured_extraction",
            "Document Extraction Agent",
            "Extract structured ESG metrics, units and reporting periods",
            ["document_extraction"]
        )

        if include_ai:
            add_task(
                "ai_document_extraction",
                "Document Extraction Agent",
                "Ask Gemini to extract only explicitly disclosed metrics",
                ["document_extraction"],
                required=False
            )

        add_task(
            "brsr_mapping",
            "ESG Mapping Agent",
            "Map extracted indicators to preliminary BRSR references",
            ["structured_extraction"]
        )

        add_task(
            "evidence_retrieval",
            "RAG Agent",
            "Retrieve supporting passages with TF-IDF and keyword search",
            ["document_extraction"]
        )

        add_task(
            "evidence_verification",
            "Verification Agent",
            "Check extracted metrics against source pages",
            ["structured_extraction", "evidence_retrieval"]
        )

        add_task(
            "conflict_detection",
            "Verification Agent",
            "Detect conflicting values, unit mismatches and period gaps",
            ["structured_extraction"]
        )

        if include_questionnaire:
            add_task(
                "questionnaire_matching",
                "ESG Mapping Agent",
                "Match catalog questions to extracted evidence",
                ["structured_extraction", "evidence_retrieval"]
            )

    if has_web_research:
        add_task(
            "web_research",
            "Research Agent",
            "Research an ESG question with grounded web search",
            required=False
        )

        add_task(
            "web_search",
            "Web Search Agent",
            "Collect external source leads for the research question",
            required=False
        )

    if has_urls:
        add_task(
            "web_scraping",
            "Web Scraping Agent",
            "Extract text from explicitly supplied public URLs",
            required=False
        )

    if include_calculations and has_documents:
        add_task(
            "ghg_calculation",
            "Calculation Agent",
            "Calculate emissions from period-matched activity data",
            ["structured_extraction", "conflict_detection"]
        )

    compliance_dependencies = []

    if has_documents:
        compliance_dependencies.append("structured_extraction")

    if include_calculations and has_documents:
        compliance_dependencies.append("ghg_calculation")

    add_task(
        "compliance_check",
        "Compliance Agent",
        "Check BRSR evidence coverage for the selected reporting period",
        compliance_dependencies
    )

    report_dependencies = ["compliance_check"]

    if has_documents:
        report_dependencies.append("evidence_verification")

    add_task(
        "report_generation",
        "Report Generation Agent",
        "Generate an evidence-based ESG PDF report",
        report_dependencies
    )

    add_task(
        "persist_results",
        "Orchestrator Agent",
        "Save accepted evidence, execution history and the report file",
        ["report_generation"],
        required=False
    )

    return {
        "workflow_name": "ESG Sustainability Intelligence Workflow",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_tasks": len(tasks),
        "tasks": tasks,
        "workflow_status": "Planned"
    }
