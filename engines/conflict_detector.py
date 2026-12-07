
# engines/conflict_detector.py

def detect_conflicts(records):
    """
    Detect identical duplicate values and conflicting values
    for the same ESG indicator, reporting period and unit.

    The engine preserves all source references.
    It never chooses which reported value is correct.
    """

    grouped_records = {}

    # ----------------------------------------------
    # 1. GROUP RECORDS BY INDICATOR, PERIOD AND UNIT
    # ----------------------------------------------

    for record in records:

        indicator = record.get("indicator")
        period = record.get("reporting_period")
        unit = record.get("unit")
        value = record.get("value")

        if None in (indicator, period, unit, value):
            continue

        try:
            numeric_value = float(
                str(value).replace(",", "").strip()
            )
        except (ValueError, TypeError):
            continue

        key = (
            str(indicator).strip().lower(),
            str(period).strip().lower(),
            str(unit).strip().lower()
        )

        grouped_records.setdefault(key, []).append({
            **record,
            "_numeric_value": numeric_value
        })

    conflicts = []
    duplicates = []

    # ----------------------------------------------
    # 2. IDENTIFY DUPLICATES AND CONFLICTS
    # ----------------------------------------------

    for key, matching_records in grouped_records.items():

        values = {
            round(record["_numeric_value"], 10)
            for record in matching_records
        }

        # Keep original source information.
        reported_values = [
            {
                "value": record["value"],
                "filename": record.get("filename"),
                "page": record.get("page"),
                "evidence": record.get("evidence")
            }
            for record in matching_records
        ]

        # ------------------------------------------
        # 3. GENUINE CONFLICT
        # ------------------------------------------

        if len(values) > 1:

            conflicts.append({
                "indicator": matching_records[0]["indicator"],
                "reporting_period": matching_records[0]["reporting_period"],
                "unit": matching_records[0]["unit"],
                "reported_values": reported_values,
                "status": "Conflict Detected - Human Review Required"
            })

        # ------------------------------------------
        # 4. IDENTICAL DUPLICATE
        # ------------------------------------------

        elif len(matching_records) > 1:

            duplicates.append({
                "indicator": matching_records[0]["indicator"],
                "reporting_period": matching_records[0]["reporting_period"],
                "unit": matching_records[0]["unit"],
                "value": matching_records[0]["value"],
                "duplicate_count": len(matching_records),
                "sources": reported_values,
                "status": "Identical Duplicate - Review Required"
            })

    # ----------------------------------------------
    # 5. RETURN DETECTION RESULTS
    # ----------------------------------------------

    return {
        "conflicts": conflicts,
        "conflict_count": len(conflicts),

        "duplicates": duplicates,
        "duplicate_count": len(duplicates),

        "status": (
            "Conflicts Detected"
            if conflicts
            else "No Conflicts Detected"
        )
    }


def review_metric_quality(records, reporting_year=None):
    """
    Extend conflict detection with unit, period and evidence gaps.

    The original detect_conflicts result is preserved.
    """

    from engines.compliance_checker import normalize_period

    result = detect_conflicts(records)
    selected = (
        normalize_period(reporting_year)
        if reporting_year is not None else None
    )

    by_indicator_period = {}
    unit_mismatches = []
    period_mismatches = []
    missing_evidence = []

    for record in records:
        indicator = record.get("indicator")
        period = record.get("reporting_period")
        unit = record.get("unit")
        evidence = str(record.get("evidence") or "").strip()

        if not evidence:
            missing_evidence.append({
                "indicator": indicator,
                "filename": record.get("filename"),
                "page": record.get("page"),
                "status": "Missing evidence text"
            })

        if selected is not None:
            actual = normalize_period(period)
            if actual not in (None, "", "NOTIDENTIFIED") and actual != selected:
                period_mismatches.append({
                    "indicator": indicator,
                    "reporting_period": period,
                    "selected_reporting_year": reporting_year,
                    "filename": record.get("filename"),
                    "page": record.get("page"),
                    "status": "Reporting-period mismatch"
                })

        if indicator and period and unit:
            key = (
                str(indicator).strip().lower(),
                str(period).strip().lower()
            )
            by_indicator_period.setdefault(key, []).append(record)

    for matching_records in by_indicator_period.values():
        units = {
            str(record.get("unit")).strip().lower()
            for record in matching_records
            if record.get("unit")
        }
        if len(units) > 1:
            unit_mismatches.append({
                "indicator": matching_records[0].get("indicator"),
                "reporting_period": matching_records[0].get(
                    "reporting_period"
                ),
                "units": sorted(units),
                "sources": [
                    {
                        "value": record.get("value"),
                        "unit": record.get("unit"),
                        "filename": record.get("filename"),
                        "page": record.get("page")
                    }
                    for record in matching_records
                ],
                "status": "Unit mismatch - human review required"
            })

    result["unit_mismatches"] = unit_mismatches
    result["unit_mismatch_count"] = len(unit_mismatches)
    result["period_mismatches"] = period_mismatches
    result["period_mismatch_count"] = len(period_mismatches)
    result["missing_evidence"] = missing_evidence
    result["missing_evidence_count"] = len(missing_evidence)

    if unit_mismatches or period_mismatches:
        result["quality_status"] = "Quality issues require human review"
    else:
        result["quality_status"] = result["status"]

    return result
