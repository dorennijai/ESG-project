
# --------------------------------------------------
# 1. BRSR REQUIREMENTS
# --------------------------------------------------

BRSR_REQUIREMENTS = [
    {
        "requirement": "Energy Consumption",
        "principle": "Principle 6",
        "reference": "Essential Indicator 1",
        "expected_metrics": [
            "Electricity Consumption",
            "Diesel Consumption",
            "LPG Consumption"
        ]
    },
    {
        "requirement": "Water Withdrawal",
        "principle": "Principle 6",
        "reference": "Essential Indicator 3",
        "expected_metrics": [
            "Water Withdrawal"
        ]
    },
    {
        "requirement": "GHG Emissions",
        "principle": "Principle 6",
        "reference": "Essential Indicator 7",
        "expected_metrics": [
            "Scope 1 Emissions",
            "Scope 2 Location-Based Emissions"
        ],
        "activity_metrics": [
            "Electricity Consumption",
            "Diesel Consumption",
            "LPG Consumption"
        ]
    },
    {
        "requirement": "Waste Management",
        "principle": "Principle 6",
        "reference": "Essential Indicator 8",
        "expected_metrics": [
            "Waste Generated",
            "Waste Recycled"
        ]
    }
]


# --------------------------------------------------
# 2. NORMALIZE REPORTING PERIOD
# --------------------------------------------------

def normalize_period(period):
    if period is None:
        return None

    period = str(period).strip().upper()
    period = period.replace("FY", "").strip()
    period = period.replace("–", "-").replace("—", "-")
    period = period.replace(" ", "")

    # Convert dashboard year (2026) to FY 2025-26
    if period.isdigit() and len(period) == 4:
        end_year = int(period)
        start_year = end_year - 1
        return f"{start_year}-{str(end_year)[-2:]}"

    return period

# --------------------------------------------------
# 3. CHECK METRIC AVAILABILITY BY PERIOD
# --------------------------------------------------

def classify_metrics(structured_data, expected_metrics, reporting_year):

    found = []
    missing = []
    period_mismatch = []
    period_unknown = []

    selected_period = normalize_period(reporting_year)

    for metric in expected_metrics:

        matching_records = [
            record for record in structured_data
            if record.get("indicator") == metric
        ]

        if not matching_records:
            missing.append(metric)
            continue

        matching_period_records = [
            record for record in matching_records
            if normalize_period(
                record.get("reporting_period")
            ) == selected_period
        ]

        if matching_period_records:
            found.append(metric)
            continue

        known_period_records = [
            record for record in matching_records
            if normalize_period(
                record.get("reporting_period")
            ) not in (None, "NOTIDENTIFIED")
        ]

        if known_period_records:
            period_mismatch.append(metric)
        else:
            period_unknown.append(metric)

    return {
        "found": found,
        "missing": missing,
        "period_mismatch": period_mismatch,
        "period_unknown": period_unknown
    }


# --------------------------------------------------
# 4. BRSR COMPLIANCE CHECKER
# --------------------------------------------------

def check_brsr_compliance(
    structured_data,
    ghg_records=None,
    reporting_year=None
):

    results = []

    ghg_records = ghg_records or []

    for requirement in BRSR_REQUIREMENTS:

        expected = requirement["expected_metrics"]

        classification = classify_metrics(
            structured_data,
            expected,
            reporting_year
        )

        found = classification["found"]
        missing = classification["missing"]
        period_mismatch = classification["period_mismatch"]
        period_unknown = classification["period_unknown"]

        # ------------------------------------------
        # GHG SPECIAL HANDLING
        # ------------------------------------------

        if requirement["requirement"] == "GHG Emissions":

            activity_metrics = requirement["activity_metrics"]

            activity_classification = classify_metrics(
                structured_data,
                activity_metrics,
                reporting_year
            )

            activity_found = activity_classification["found"]

            calculated_count = len(ghg_records)

            if len(found) == len(expected):

                status = "Evidence Located - Review Required"

            elif found:

                status = "Partial Evidence - Review Required"

            elif period_mismatch or period_unknown:

                status = "Reporting Period Review Required"

            elif activity_found and calculated_count > 0:

                status = (
                    "Activity Data and Calculated Emissions "
                    "Available - Review Required"
                )

            elif activity_found:

                status = (
                    "Activity Data Located - "
                    "Direct GHG Disclosure Not Found"
                )

            else:

                status = "No Evidence Located"

            results.append({
                "requirement": requirement["requirement"],
                "principle": requirement["principle"],
                "reference": requirement["reference"],
                "reporting_year": reporting_year,
                "expected_metrics": ", ".join(expected),
                "evidence_found": ", ".join(found) if found else "None",
                "not_found_in_uploads": (
                    ", ".join(missing) if missing else "None"
                ),
                "period_mismatch": (
                    ", ".join(period_mismatch)
                    if period_mismatch else "None"
                ),
                "period_not_identified": (
                    ", ".join(period_unknown)
                    if period_unknown else "None"
                ),
                "activity_data_found": (
                    ", ".join(activity_found)
                    if activity_found else "None"
                ),
                "calculated_ghg_records": calculated_count,
                "status": status
            })

            continue

        # ------------------------------------------
        # STANDARD REQUIREMENT CHECK
        # ------------------------------------------

        if len(found) == len(expected):

            status = "Evidence Located - Review Required"

        elif found:

            status = "Partial Evidence - Review Required"

        elif period_mismatch or period_unknown:

            status = "Reporting Period Review Required"

        else:

            status = "No Evidence Located"

        results.append({
            "requirement": requirement["requirement"],
            "principle": requirement["principle"],
            "reference": requirement["reference"],
            "reporting_year": reporting_year,
            "expected_metrics": ", ".join(expected),
            "evidence_found": ", ".join(found) if found else "None",
            "not_found_in_uploads": (
                ", ".join(missing) if missing else "None"
            ),
            "period_mismatch": (
                ", ".join(period_mismatch)
                if period_mismatch else "None"
            ),
            "period_not_identified": (
                ", ".join(period_unknown)
                if period_unknown else "None"
            ),
            "status": status
        })

    return results
