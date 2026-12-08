import pandas as pd

from engines.audit_store import (
    get_agent_executions,
    get_compliance_history,
    get_generated_reports,
    get_workflow_runs,
)
from engines.evidence_register import get_all_evidence
from engines.ghg_results_store import get_ghg_results


def get_dashboard_context(company=None, reporting_year=None):
    evidence = get_all_evidence(company, reporting_year)
    ghg = get_ghg_results(company, reporting_year)
    workflows = get_workflow_runs(company, reporting_year)

    scope_totals = {}
    for record in ghg:
        scope = record.get("scope")
        if scope not in ("Scope 1", "Scope 2", "Scope 3"):
            continue
        scope_totals[scope] = scope_totals.get(scope, 0.0) + float(
            record.get("emissions_tonnes") or 0
        )

    verified = sum(
        1 for record in evidence
        if str(record.get("status", "")).startswith("Verified")
    )

    return {
        "evidence": evidence,
        "ghg": ghg,
        "workflows": workflows,
        "scope_totals": scope_totals,
        "verified_evidence": verified,
        "documents": len({
            record.get("filename")
            for record in evidence
            if record.get("filename")
        }),
    }


def ghg_trend_dataframe(records):
    if not records:
        return pd.DataFrame(columns=["Reporting year", "Scope 1", "Scope 2"])

    grouped = {}
    for record in records:
        year = str(record.get("reporting_year") or "Unknown")
        scope = record.get("scope")
        if scope not in ("Scope 1", "Scope 2"):
            continue
        grouped.setdefault(year, {"Scope 1": 0.0, "Scope 2": 0.0})
        grouped[year][scope] += float(record.get("emissions_tonnes") or 0)

    return pd.DataFrame([
        {
            "Reporting year": year,
            "Scope 1": values["Scope 1"],
            "Scope 2": values["Scope 2"],
        }
        for year, values in sorted(grouped.items())
    ])
