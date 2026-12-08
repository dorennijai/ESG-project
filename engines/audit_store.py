import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone

from engines.database import get_database_path
from engines.evidence_register import save_evidence


def _connect():
    return sqlite3.connect(get_database_path())


def initialize_audit_database():
    """Create audit tables without changing existing evidence data."""

    with _connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                name TEXT,
                reporting_year TEXT,
                updated_at TEXT,
                PRIMARY KEY (name, reporting_year)
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                workflow_id TEXT,
                company TEXT,
                reporting_year TEXT,
                filename TEXT,
                page_count INTEGER,
                characters INTEGER,
                requires_ocr INTEGER,
                extraction_error TEXT,
                created_at TEXT
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_executions (
                id TEXT PRIMARY KEY,
                workflow_id TEXT,
                company TEXT,
                reporting_year TEXT,
                agent_name TEXT,
                task_id TEXT,
                status TEXT,
                started_at TEXT,
                ended_at TEXT,
                duration_seconds REAL,
                error_message TEXT,
                input_summary TEXT,
                output_summary TEXT
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS compliance_results (
                id TEXT PRIMARY KEY,
                workflow_id TEXT,
                company TEXT,
                reporting_year TEXT,
                requirement TEXT,
                status TEXT,
                payload TEXT,
                created_at TEXT
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS generated_reports (
                id TEXT PRIMARY KEY,
                workflow_id TEXT,
                company TEXT,
                reporting_year TEXT,
                file_path TEXT,
                byte_size INTEGER,
                created_at TEXT
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS workflow_runs (
                id TEXT PRIMARY KEY,
                company TEXT,
                reporting_year TEXT,
                status TEXT,
                started_at TEXT,
                ended_at TEXT,
                duration_seconds REAL,
                task_count INTEGER,
                summary TEXT
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS evidence_approvals (
                id TEXT PRIMARY KEY,
                workflow_id TEXT,
                company TEXT,
                reporting_year TEXT,
                question_id TEXT,
                indicator TEXT,
                decision TEXT,
                reviewer TEXT,
                comment TEXT,
                created_at TEXT
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS workflow_checkpoints (
                id TEXT PRIMARY KEY,
                workflow_id TEXT,
                company TEXT,
                reporting_year TEXT,
                checkpoint_task TEXT,
                status TEXT,
                payload TEXT,
                created_at TEXT
            )
        """)


def _identifier(*parts):
    text = "|".join(str(part) for part in parts)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _summary(value):
    try:
        return json.dumps(value, default=str, ensure_ascii=False)[:2000]
    except TypeError:
        return str(value)[:2000]


def persist_workflow(result, report_directory="reports"):
    """
    Save evidence, documents, compliance, report metadata and agent history.

    Only metrics whose reporting period matches the selected year are
    written to the evidence register.
    """

    initialize_audit_database()

    workflow_id = result.get("workflow_id")
    company = result.get("company")
    reporting_year = str(result.get("reporting_year"))
    created_at = datetime.now(timezone.utc).isoformat()
    outputs = result.get("outputs") or {}

    accepted = outputs.get("accepted_evidence") or []
    saved_evidence = save_evidence(
        accepted,
        company,
        reporting_year
    )

    os.makedirs(report_directory, exist_ok=True)
    report_path = None
    byte_size = 0
    pdf_bytes = (outputs.get("report") or {}).get("pdf_bytes")

    if pdf_bytes:
        safe_company = "".join(
            character if character.isalnum() else "_"
            for character in company
        )[:40]
        report_path = os.path.join(
            report_directory,
            f"{safe_company}_{reporting_year}_{workflow_id[:8]}.pdf"
        )
        with open(report_path, "wb") as handle:
            handle.write(pdf_bytes)
        byte_size = len(pdf_bytes)

    with _connect() as connection:
        connection.execute("""
            INSERT INTO companies (name, reporting_year, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(name, reporting_year)
            DO UPDATE SET updated_at = excluded.updated_at
        """, (company, reporting_year, created_at))

        connection.execute("""
            INSERT OR REPLACE INTO workflow_runs (
                id, company, reporting_year, status, started_at,
                ended_at, duration_seconds, task_count, summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            workflow_id,
            company,
            reporting_year,
            result.get("workflow_status"),
            result.get("started_at"),
            result.get("ended_at"),
            result.get("duration_seconds"),
            len(result.get("tasks") or []),
            _summary(result.get("summary"))
        ))

        for document in outputs.get("documents") or []:
            connection.execute("""
                INSERT OR REPLACE INTO documents (
                    id, workflow_id, company, reporting_year, filename,
                    page_count, characters, requires_ocr,
                    extraction_error, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                _identifier(
                    workflow_id,
                    document.get("filename")
                ),
                workflow_id,
                company,
                reporting_year,
                document.get("filename"),
                document.get("page_count"),
                document.get("characters"),
                1 if document.get("requires_ocr") else 0,
                document.get("extraction_error"),
                created_at
            ))

        for task in result.get("tasks") or []:
            connection.execute("""
                INSERT OR REPLACE INTO agent_executions (
                    id, workflow_id, company, reporting_year, agent_name,
                    task_id, status, started_at, ended_at,
                    duration_seconds, error_message, input_summary,
                    output_summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                _identifier(workflow_id, task.get("task_id")),
                workflow_id,
                company,
                reporting_year,
                task.get("agent"),
                task.get("task_id"),
                task.get("status"),
                task.get("started_at"),
                task.get("ended_at"),
                task.get("duration_seconds"),
                task.get("error"),
                _summary(task.get("input_summary")),
                _summary(task.get("output_summary"))
            ))

        for item in outputs.get("compliance") or []:
            connection.execute("""
                INSERT OR REPLACE INTO compliance_results (
                    id, workflow_id, company, reporting_year,
                    requirement, status, payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                _identifier(
                    workflow_id,
                    item.get("requirement")
                ),
                workflow_id,
                company,
                reporting_year,
                item.get("requirement"),
                item.get("status"),
                _summary(item),
                created_at
            ))

        if report_path:
            connection.execute("""
                INSERT OR REPLACE INTO generated_reports (
                    id, workflow_id, company, reporting_year,
                    file_path, byte_size, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                _identifier(workflow_id, report_path),
                workflow_id,
                company,
                reporting_year,
                report_path,
                byte_size,
                created_at
            ))

    return {
        "workflow_id": workflow_id,
        "evidence_saved": saved_evidence,
        "report_path": report_path,
        "report_bytes": byte_size,
        "status": "Saved"
    }


def fetch_rows(query, parameters=()):
    initialize_audit_database()
    with _connect() as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(query, parameters).fetchall()
    return [dict(row) for row in rows]


def get_workflow_runs(company=None, reporting_year=None):
    sql = "SELECT * FROM workflow_runs WHERE 1=1"
    parameters = []
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    if reporting_year:
        sql += " AND reporting_year = ?"
        parameters.append(str(reporting_year))
    sql += " ORDER BY started_at DESC"
    return fetch_rows(sql, parameters)


def get_agent_executions(workflow_id=None, company=None):
    sql = "SELECT * FROM agent_executions WHERE 1=1"
    parameters = []
    if workflow_id:
        sql += " AND workflow_id = ?"
        parameters.append(workflow_id)
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    sql += " ORDER BY started_at"
    return fetch_rows(sql, parameters)


def get_documents(company=None, reporting_year=None):
    sql = "SELECT * FROM documents WHERE 1=1"
    parameters = []
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    if reporting_year:
        sql += " AND reporting_year = ?"
        parameters.append(str(reporting_year))
    sql += " ORDER BY filename"
    return fetch_rows(sql, parameters)


def get_compliance_history(company=None, reporting_year=None):
    sql = "SELECT * FROM compliance_results WHERE 1=1"
    parameters = []
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    if reporting_year:
        sql += " AND reporting_year = ?"
        parameters.append(str(reporting_year))
    sql += " ORDER BY requirement"
    return fetch_rows(sql, parameters)


def get_generated_reports(company=None, reporting_year=None):
    sql = "SELECT * FROM generated_reports WHERE 1=1"
    parameters = []
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    if reporting_year:
        sql += " AND reporting_year = ?"
        parameters.append(str(reporting_year))
    sql += " ORDER BY created_at DESC"
    return fetch_rows(sql, parameters)


def save_evidence_approval(
    company,
    reporting_year,
    question_id,
    indicator,
    decision,
    reviewer="Human reviewer",
    comment="",
    workflow_id=None,
):
    initialize_audit_database()
    created_at = datetime.now(timezone.utc).isoformat()
    approval_id = _identifier(
        workflow_id or company,
        company,
        reporting_year,
        question_id,
        indicator,
        created_at,
    )
    with _connect() as connection:
        connection.execute("""
            INSERT INTO evidence_approvals (
                id, workflow_id, company, reporting_year, question_id,
                indicator, decision, reviewer, comment, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            approval_id,
            workflow_id,
            company,
            str(reporting_year),
            question_id,
            indicator,
            decision,
            reviewer,
            comment,
            created_at,
        ))
    return approval_id


def get_evidence_approvals(company=None, reporting_year=None):
    sql = "SELECT * FROM evidence_approvals WHERE 1=1"
    parameters = []
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    if reporting_year:
        sql += " AND reporting_year = ?"
        parameters.append(str(reporting_year))
    sql += " ORDER BY created_at DESC"
    return fetch_rows(sql, parameters)


def get_workflow_checkpoints(workflow_id=None, company=None, reporting_year=None):
    sql = "SELECT * FROM workflow_checkpoints WHERE 1=1"
    parameters = []
    if workflow_id:
        sql += " AND workflow_id = ?"
        parameters.append(workflow_id)
    if company:
        sql += " AND company = ?"
        parameters.append(company)
    if reporting_year:
        sql += " AND reporting_year = ?"
        parameters.append(str(reporting_year))
    sql += " ORDER BY created_at"
    return fetch_rows(sql, parameters)


def save_workflow_checkpoint(
    workflow_id,
    company,
    reporting_year,
    checkpoint_task,
    status,
    payload=None,
):
    initialize_audit_database()
    created_at = datetime.now(timezone.utc).isoformat()
    checkpoint_id = _identifier(
        workflow_id,
        checkpoint_task,
        status,
        created_at,
    )
    with _connect() as connection:
        connection.execute("""
            INSERT INTO workflow_checkpoints (
                id, workflow_id, company, reporting_year,
                checkpoint_task, status, payload, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            checkpoint_id,
            workflow_id,
            company,
            str(reporting_year),
            checkpoint_task,
            status,
            _summary(payload or {}),
            created_at,
        ))
    return checkpoint_id
