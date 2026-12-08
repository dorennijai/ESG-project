"""
Convert structured ESG metrics into GHG workflow activity records.

Reported emission totals stay separate from activity data used
for calculation. Conflicting or wrong-period values are excluded.
"""

from engines.compliance_checker import normalize_period
from engines.unit_converter import convert_activity_unit


SCOPE_BY_INDICATOR = {
    "Electricity Consumption": "Scope 2",
    "Diesel Consumption": "Scope 1",
    "LPG Consumption": "Scope 1",
    "Scope 3 Category 6 Business Travel": "Scope 3",
    "Scope 3 Category 1 Purchased Goods": "Scope 3"
}

REPORTED_EMISSION_INDICATORS = {
    "Scope 1 Emissions": "Scope 1",
    "Scope 2 Location-Based Emissions": "Scope 2",
    "Scope 2 Emissions": "Scope 2",
    "Scope 3 Emissions": "Scope 3"
}

BASE_UNITS = {
    "Electricity Consumption": "kWh",
    "Diesel Consumption": "litres",
    "LPG Consumption": "kg",
    "Scope 3 Category 6 Business Travel": "km",
    "Scope 3 Category 1 Purchased Goods": "currency"
}


def _numeric(value):
    return float(str(value).replace(",", "").strip())


def _period_matches(record, reporting_year):
    selected = normalize_period(reporting_year)
    actual = normalize_period(record.get("reporting_period"))
    if actual in (None, "", "NOTIDENTIFIED"):
        return False
    return actual == selected


def prepare_ghg_activities(
    structured_metrics,
    reporting_year,
    country="India",
    accepted_extra_metrics=None
):
    """
    Build calculation inputs from deterministic extraction.

    accepted_extra_metrics may contain AI metrics that have already
    been verified against source text. Unverified AI values are ignored.
    """

    candidates = list(structured_metrics or [])
    for metric in accepted_extra_metrics or []:
        if metric.get("verification_status") != "Verified":
            continue
        if metric.get("extraction_method") != "Gemini AI":
            continue
        candidates.append(metric)

    reported = []
    excluded = []
    grouped = {}

    for record in candidates:
        indicator = record.get("indicator")

        if indicator in REPORTED_EMISSION_INDICATORS:
            reported.append({
                **record,
                "scope": REPORTED_EMISSION_INDICATORS[indicator],
                "figure_type": "Reported emissions",
                "calculation_use": (
                    "Not used as an activity input. "
                    "Reported totals are not added to calculated totals."
                )
            })
            continue

        if indicator not in SCOPE_BY_INDICATOR:
            continue

        value = record.get("value")
        unit = record.get("unit")

        if value is None or not unit:
            excluded.append({
                "indicator": indicator,
                "reason": "Missing activity value or unit.",
                "filename": record.get("filename"),
                "page": record.get("page")
            })
            continue

        if not _period_matches(record, reporting_year):
            excluded.append({
                "indicator": indicator,
                "reason": (
                    "Reporting period does not match the selected "
                    f"reporting year {reporting_year}."
                ),
                "reporting_period": record.get("reporting_period"),
                "filename": record.get("filename"),
                "page": record.get("page")
            })
            continue

        try:
            activity_value = _numeric(value)
        except (TypeError, ValueError):
            excluded.append({
                "indicator": indicator,
                "reason": "Activity value is not numeric.",
                "filename": record.get("filename"),
                "page": record.get("page")
            })
            continue

        base_unit = BASE_UNITS[indicator]
        try:
            converted = convert_activity_unit(
                activity_value,
                unit,
                base_unit
            )
        except ValueError as error:
            excluded.append({
                "indicator": indicator,
                "reason": f"Unit validation failed: {error}",
                "unit": unit,
                "filename": record.get("filename"),
                "page": record.get("page")
            })
            continue

        key = indicator
        grouped.setdefault(key, []).append({
            "indicator": indicator,
            "activity_value": converted["converted_value"],
            "activity_unit": converted["converted_unit"],
            "original_value": activity_value,
            "original_unit": unit,
            "country": country,
            "reporting_year": str(reporting_year),
            "scope": SCOPE_BY_INDICATOR[indicator],
            "filename": record.get("filename"),
            "page": record.get("page"),
            "line": record.get("line"),
            "evidence": record.get("evidence"),
            "reporting_period": record.get("reporting_period")
        })

    activity_records = []
    duplicates_collapsed = []

    for indicator, records in grouped.items():
        distinct_values = {
            round(item["activity_value"], 6) for item in records
        }

        if len(distinct_values) > 1:
            excluded.append({
                "indicator": indicator,
                "reason": (
                    "Conflicting activity values for the selected "
                    "reporting period. None of the values were calculated."
                ),
                "values": sorted(distinct_values),
                "sources": [
                    {
                        "filename": item["filename"],
                        "page": item["page"],
                        "value": item["original_value"],
                        "unit": item["original_unit"]
                    }
                    for item in records
                ]
            })
            continue

        chosen = records[0]
        if len(records) > 1:
            duplicates_collapsed.append({
                "indicator": indicator,
                "value": chosen["original_value"],
                "unit": chosen["original_unit"],
                "source_count": len(records),
                "status": (
                    "Identical activity retained once so emissions "
                    "are not counted twice."
                )
            })

        activity_records.append(chosen)

    return {
        "activity_records": activity_records,
        "reported_emissions": reported,
        "excluded": excluded,
        "duplicates_collapsed": duplicates_collapsed,
        "scope_3_coverage": (
            "Incomplete. No Scope 3 category activity data or "
            "official Scope 3 factors are included."
        ),
        "factor_notice": (
            "Calculations use demonstration emission factors labelled "
            "in the factor registry. They are not official factors."
        )
    }
