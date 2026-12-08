"""Calculation agent. Emissions math stays in the deterministic engines."""

from engines.activity_preparation import prepare_ghg_activities
from engines.ghg_workflow import run_ghg_assessment


def run_calculations(
    structured_metrics,
    reporting_year,
    company,
    verified_ai_metrics=None,
    country="India",
    save_results=True
):
    preparation = prepare_ghg_activities(
        structured_metrics,
        reporting_year,
        country=country,
        accepted_extra_metrics=verified_ai_metrics
    )

    if not preparation["activity_records"]:
        return {
            "agent": "Calculation Agent",
            "responsibility": (
                "Prepare activity data and calculate greenhouse gas emissions"
            ),
            "status": "Success",
            "preparation": preparation,
            "assessment": {
                "calculation_results": [],
                "failed_records": preparation["excluded"],
                "aggregation": {
                    "scope_totals": [],
                    "overall_totals": [],
                    "status": "No eligible activity data"
                },
                "status": "No eligible activity data"
            },
            "scope_3_coverage": preparation["scope_3_coverage"],
            "factor_notice": preparation["factor_notice"]
        }

    assessment = run_ghg_assessment(
        preparation["activity_records"],
        company=company if save_results else None
    )

    return {
        "agent": "Calculation Agent",
        "responsibility": (
            "Prepare activity data and calculate greenhouse gas emissions"
        ),
        "status": "Success",
        "preparation": preparation,
        "assessment": assessment,
        "scope_3_coverage": preparation["scope_3_coverage"],
        "factor_notice": preparation["factor_notice"]
    }
