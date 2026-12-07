"""Compliance agent for period-aware BRSR evidence coverage."""

from engines.compliance_checker import check_brsr_compliance


def check_compliance(structured_metrics, ghg_records, reporting_year):
    results = check_brsr_compliance(
        structured_data=structured_metrics or [],
        ghg_records=ghg_records or [],
        reporting_year=reporting_year
    )

    located = sum(
        1 for item in results
        if str(item.get("status", "")).startswith("Evidence Located")
    )

    return {
        "agent": "Compliance Agent",
        "responsibility": (
            "Check whether uploaded evidence covers selected BRSR areas "
            "for the chosen reporting period"
        ),
        "status": "Success",
        "results": results,
        "requirements": len(results),
        "fully_located": located,
        "coverage_ratio": (
            located / len(results) if results else 0
        ),
        "limitation": (
            "Coverage means evidence was located for review. "
            "It is not a legal compliance opinion."
        )
    }
