
import sqlite3
import hashlib
import os

from engines.database import get_database_path


def initialize_database():
    """Create the evidence register database and table."""

    connection = sqlite3.connect(get_database_path())

    connection.execute("""
        CREATE TABLE IF NOT EXISTS evidence (
            id TEXT PRIMARY KEY,
            company TEXT,
            reporting_year TEXT,
            indicator TEXT,
            value REAL,
            unit TEXT,
            reporting_period TEXT,
            filename TEXT,
            location TEXT,
            evidence TEXT,
            status TEXT
        )
    """)

    connection.commit()
    connection.close()


def save_evidence(records, company, reporting_year):
    """Save extracted ESG records without creating duplicates."""

    connection = sqlite3.connect(get_database_path())
    saved_count = 0

    for record in records:

        filename = str(record.get("filename", "Unknown"))
        location = str(record.get("page", "Unknown"))
        indicator = str(record.get("indicator", "Unknown"))
        value = record.get("value")
        unit = str(record.get("unit", ""))
        evidence_text = str(record.get("evidence", ""))

        unique_text = (
            f"{company}|{reporting_year}|{filename}|"
            f"{location}|{indicator}|{value}|{unit}|{evidence_text}"
        )

        record_id = hashlib.sha256(
            unique_text.encode("utf-8")
        ).hexdigest()

        cursor = connection.execute("""
            INSERT OR IGNORE INTO evidence (
                id, company, reporting_year, indicator,
                value, unit, reporting_period, filename,
                location, evidence, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record_id,
            company,
            reporting_year,
            indicator,
            value,
            unit,
            record.get("reporting_period", "Not identified"),
            filename,
            location,
            evidence_text,
            record.get("status", "Pending Human Review")
        ))

        saved_count += cursor.rowcount

    connection.commit()
    connection.close()

    return saved_count


def get_all_evidence(company=None, reporting_year=None):
    """Retrieve all stored evidence records."""

    connection = sqlite3.connect(get_database_path())

    conditions = []
    parameters = []
    if company:
        conditions.append("company = ?")
        parameters.append(company)
    if reporting_year:
        conditions.append("reporting_year = ?")
        parameters.append(str(reporting_year))

    query = """
        SELECT
            company,
            reporting_year,
            indicator,
            value,
            unit,
            reporting_period,
            filename,
            location,
            evidence,
            status
        FROM evidence
    """
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY filename, indicator"

    cursor = connection.execute(query, parameters)

    columns = [
        "company",
        "reporting_year",
        "indicator",
        "value",
        "unit",
        "reporting_period",
        "filename",
        "location",
        "evidence",
        "status"
    ]

    records = cursor.fetchall()
    connection.close()

    return [
        dict(zip(columns, row))
        for row in records
    ]
