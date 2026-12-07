
import sqlite3
import hashlib
import json

from datetime import datetime, timezone

from engines.database import get_database_path


# --------------------------------------------------
# 1. DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_ghg_database():
    """
    Create the GHG table and safely add missing columns.
    Existing records are preserved.
    """

    with sqlite3.connect(get_database_path()) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS ghg_results (
                id TEXT PRIMARY KEY,
                assessment_id TEXT,
                company TEXT,
                reporting_year TEXT,
                indicator TEXT,
                scope TEXT,
                activity_value REAL,
                activity_unit TEXT,
                converted_activity_value REAL,
                converted_activity_unit TEXT,
                emission_factor REAL,
                factor_unit TEXT,
                emissions_basis TEXT,
                emissions_kg REAL,
                emissions_tonnes REAL,
                factor_source TEXT,
                factor_year TEXT,
                factor_version TEXT,
                country TEXT,
                status TEXT,
                created_at TEXT
            )
        """)

        cursor = connection.execute(
            "PRAGMA table_info(ghg_results)"
        )

        existing_columns = {
            row[1] for row in cursor.fetchall()
        }

        new_columns = {
            "source_filename": "TEXT",
            "source_page": "TEXT",
            "source_line": "TEXT",
            "source_evidence": "TEXT",
            "reporting_period": "TEXT"
        }

        for column, data_type in new_columns.items():

            if column not in existing_columns:

                connection.execute(
                    f"ALTER TABLE ghg_results "
                    f"ADD COLUMN {column} {data_type}"
                )


# --------------------------------------------------
# 2. CREATE STABLE RECORD IDENTIFIERS
# --------------------------------------------------

def create_record_fingerprint(record):
    """
    Create a stable representation of a GHG calculation.

    Identical calculation records produce identical fingerprints.
    """

    stable_fields = [
        "indicator",
        "scope",
        "original_activity_value",
        "original_activity_unit",
        "converted_activity_value",
        "converted_activity_unit",
        "emission_factor",
        "factor_unit",
        "emissions_basis",
        "emissions_kg",
        "emissions_tonnes",
        "factor_source",
        "factor_year",
        "factor_version",
        "country",
        "source_filename",
        "source_page",
        "source_line",
        "source_evidence",
        "reporting_period"
    ]

    stable_data = {
        field: record.get(field)
        for field in stable_fields
    }

    return json.dumps(
        stable_data,
        sort_keys=True,
        default=str
    )


# --------------------------------------------------
# 3. SAVE GHG RESULTS WITHOUT DUPLICATES
# --------------------------------------------------

def save_ghg_results(assessment, company, reporting_year):
    """
    Save GHG calculations.

    Identical assessments are not saved again.
    Changed assessments receive a new assessment ID.
    """

    initialize_ghg_database()

    calculation_results = assessment.get(
        "calculation_results", []
    )

    if not calculation_results:

        return {
            "assessment_id": None,
            "saved_count": 0,
            "status": "No Calculation Results"
        }

    # Create stable fingerprints for every calculation
    fingerprints = [
        create_record_fingerprint(record)
        for record in calculation_results
    ]

    # Sort fingerprints so record order does not matter
    fingerprints.sort()

    assessment_data = {
        "company": company.strip().lower(),
        "reporting_year": str(reporting_year),
        "records": fingerprints
    }

    assessment_text = json.dumps(
        assessment_data,
        sort_keys=True
    )

    # Stable assessment ID
    assessment_id = hashlib.sha256(
        assessment_text.encode("utf-8")
    ).hexdigest()

    created_at = datetime.now(timezone.utc).isoformat()

    saved_count = 0

    with sqlite3.connect(get_database_path()) as connection:

        for record, fingerprint in zip(
            calculation_results,
            [create_record_fingerprint(r) for r in calculation_results]
        ):

            # Stable record ID based on assessment and calculation
            record_text = f"{assessment_id}|{fingerprint}"

            record_id = hashlib.sha256(
                record_text.encode("utf-8")
            ).hexdigest()

            cursor = connection.execute("""
                INSERT OR IGNORE INTO ghg_results (
                    id,
                    assessment_id,
                    company,
                    reporting_year,
                    indicator,
                    scope,
                    activity_value,
                    activity_unit,
                    converted_activity_value,
                    converted_activity_unit,
                    emission_factor,
                    factor_unit,
                    emissions_basis,
                    emissions_kg,
                    emissions_tonnes,
                    factor_source,
                    factor_year,
                    factor_version,
                    country,
                    status,
                    created_at,
                    source_filename,
                    source_page,
                    source_line,
                    source_evidence,
                    reporting_period
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (
                record_id,
                assessment_id,
                company,
                str(reporting_year),
                record.get("indicator"),
                record.get("scope"),
                record.get("original_activity_value"),
                record.get("original_activity_unit"),
                record.get("converted_activity_value"),
                record.get("converted_activity_unit"),
                record.get("emission_factor"),
                record.get("factor_unit"),
                record.get("emissions_basis"),
                record.get("emissions_kg"),
                record.get("emissions_tonnes"),
                record.get("factor_source"),
                record.get("factor_year"),
                record.get("factor_version"),
                record.get("country"),
                record.get("status"),
                created_at,
                record.get("source_filename"),
                record.get("source_page"),
                record.get("source_line"),
                record.get("source_evidence"),
                record.get("reporting_period")
            ))

            saved_count += cursor.rowcount

    if saved_count > 0:
        status = "Saved Successfully"
    else:
        status = "Duplicate Assessment - No New Records Saved"

    return {
        "assessment_id": assessment_id,
        "saved_count": saved_count,
        "status": status
    }


# --------------------------------------------------
# 4. RETRIEVE GHG RESULTS
# --------------------------------------------------

def get_ghg_results(company=None, reporting_year=None):
    """
    Retrieve GHG calculations.

    Optional filters:
    company
    reporting_year
    """

    initialize_ghg_database()

    query = """
        SELECT *
        FROM ghg_results
    """

    conditions = []
    parameters = []

    if company:

        conditions.append("company = ?")
        parameters.append(company)

    if reporting_year:

        conditions.append("reporting_year = ?")
        parameters.append(str(reporting_year))

    if conditions:

        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY created_at DESC"

    with sqlite3.connect(get_database_path()) as connection:

        connection.row_factory = sqlite3.Row

        cursor = connection.execute(
            query,
            parameters
        )

        return [
            dict(row)
            for row in cursor.fetchall()
        ]
