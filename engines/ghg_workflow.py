
from engines.ghg_engine import calculate_ghg_emissions
from engines.ghg_aggregator import aggregate_emissions
from engines.ghg_results_store import save_ghg_results


def run_ghg_assessment(activity_records, company=None):
    """
    Calculate, aggregate and optionally save GHG emissions.
    Preserve original document evidence for traceability.
    """

    calculation_results = []
    failed_records = []

    # Step 1: Calculate emissions for each activity
    for record in activity_records:
        try:
            result = calculate_ghg_emissions(
                indicator=record["indicator"],
                activity_value=record["activity_value"],
                activity_unit=record["activity_unit"],
                country=record["country"],
                reporting_year=record["reporting_year"],
                scope=record["scope"]
            )

            # Step 2: Preserve original document evidence
            result.update({
                "source_filename": record.get("filename"),
                "source_page": record.get("page"),
                "source_line": record.get("line"),
                "source_evidence": record.get("evidence"),
                "reporting_period": record.get("reporting_period")
            })

            calculation_results.append(result)

        except (ValueError, KeyError) as error:
            failed_records.append({
                "indicator": record.get("indicator", "Unknown"),
                "source_filename": record.get("filename"),
                "source_page": record.get("page"),
                "source_line": record.get("line"),
                "source_evidence": record.get("evidence"),
                "error": str(error)
            })

    # Step 3: Aggregate successful calculations
    aggregation = aggregate_emissions(calculation_results)

    # Step 4: Determine workflow status
    if failed_records and calculation_results:
        status = "Partially Completed"
    elif failed_records:
        status = "Failed"
    else:
        status = "Completed"

    assessment = {
        "calculation_results": calculation_results,
        "failed_records": failed_records,
        "aggregation": aggregation,
        "status": status
    }

    # Step 5: Save results when company is provided
    if company and calculation_results:

        reporting_years = {
            str(record["reporting_year"])
            for record in activity_records
            if "reporting_year" in record
        }

        if len(reporting_years) != 1:
            raise ValueError(
                "All activity records must belong to the same "
                "reporting year before saving."
            )

        reporting_year = reporting_years.pop()

        assessment["database_save"] = save_ghg_results(
            assessment=assessment,
            company=company,
            reporting_year=reporting_year
        )

    return assessment
