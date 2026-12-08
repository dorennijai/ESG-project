import pandas as pd
import streamlit as st
from engines.audit_store import (
    get_agent_executions,
    get_workflow_checkpoints,
    get_workflow_runs,
)
from engines.agent_registry import get_agent_registry


logical_agents = [
    "Orchestrator",
    "Planner",
    "Research",
    "Web Search",
    "Web Scraping",
    "Document Extraction",
    "ESG Mapping",
    "RAG Evidence",
    "Calculation",
    "Compliance",
    "Evidence Verification",
    "Report Generation",
]

result = st.session_state.workflow_result
task_records = []
if result:
    task_records = result.get("tasks") or []
else:
    runs = get_workflow_runs(
        st.session_state.company,
        st.session_state.reporting_year,
    )
    if runs:
        latest = runs[0]
        task_records = get_agent_executions(latest["id"])

task_records = [
    record for record in task_records
    if isinstance(record, dict)
]

executed_by_id = {record["task_id"]: record for record in task_records}
executed_by_agent = {
    record.get("agent") or record.get("agent_name"): record
    for record in task_records
    if record.get("agent") or record.get("agent_name")
}

rows = []
for agent in logical_agents:
    record = executed_by_agent.get(agent)
    if record is None:
        for task in task_records:
            if agent.lower() in str(task.get("agent") or task.get("agent_name") or "").lower():
                record = task
                break
    output_summary = record.get("output_summary") if record else {}
    if not isinstance(output_summary, dict):
        output_summary = {}
    rows.append({
        "Logical agent": agent,
        "Task": record.get("task_id") if record else "Not executed",
        "Status": record.get("status") if record else "Pending",
        "Duration (seconds)": record.get("duration_seconds") if record else None,
        "Error": record.get("error") or record.get("error_message") if record else "",
        "Retry count": (
            output_summary.get("retry_count", 0)
            if record else 0
        ),
        "Cost": (
            output_summary.get("cost")
            if record else "Not measured"
        ),
        "Tokens": (
            output_summary.get("tokens")
            if record else "Not measured"
        ),
    })

st.dataframe(
    pd.DataFrame(rows),
    hide_index=True,
    alt="Status of the 12 logical ESG agents",
    width="stretch",
)

registry = get_agent_registry()
st.subheader("Agent registry")
registry_rows = []
for key, record in registry.items():
    registry_rows.append({
        "Agent": record["name"],
        "Status": record["status"],
        "Input schema": str(record["input_schema"]),
        "Output schema": str(record["output_schema"]),
        "Tools": ", ".join(record["tools"]),
    })
st.dataframe(
    pd.DataFrame(registry_rows),
    hide_index=True,
    alt="Dynamic agent registry schemas and tools",
    width="stretch",
)

if result:
    st.caption(
        f"Workflow {result['workflow_id']} — {result['workflow_status']} "
        f"— {result['duration_seconds']} seconds"
    )
    checkpoint_rows = get_workflow_checkpoints(result["workflow_id"])
    if checkpoint_rows:
        st.subheader("Workflow checkpoints")
        st.dataframe(
            pd.DataFrame(checkpoint_rows),
            hide_index=True,
            alt="Workflow checkpoint audit trail",
            width="stretch",
        )
else:
    st.info("Run a workflow from Document Intelligence to update real agent statuses.")
