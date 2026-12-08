"""
Orchestrator for the ESG workflow.

Each task is successful only after its function returns successfully.
Optional research and AI failures do not stop document processing.
"""

import logging
import uuid
from datetime import datetime, timezone

from agents.calculation_agent import run_calculations
from agents.compliance_agent import check_compliance
from agents.document_agent import extract_document_metrics
from agents.document_extraction_agent import (
    extract_structured,
    extract_uploaded_documents,
    identify_indicators
)
from agents.esg_mapping_agent import map_esg_metrics, match_questionnaire
from agents.evidence_verification_agent import review_extracted_metrics
from agents.planner_agent import create_esg_execution_plan
from agents.rag_agent import retrieve_evidence
from agents.report_generation_agent import generate_report
from agents.research_agent import research_esg_topic
from agents.web_scraping_agent import scrape_webpage
from agents.web_search_agent import search_web
from engines.audit_store import (
    persist_workflow,
    save_workflow_checkpoint,
)
from engines.compliance_checker import normalize_period
from engines.llm_client import get_llm_status


LOGGER = logging.getLogger("esg.orchestrator")


def _now():
    return datetime.now(timezone.utc)


def _order_tasks(tasks):
    pending = list(tasks)
    ordered = []

    while pending:
        ready = [
            task for task in pending
            if all(
                dependency not in {item["task_id"] for item in pending}
                for dependency in task["depends_on"]
            )
        ]
        if not ready:
            raise RuntimeError("The execution plan contains a dependency cycle.")
        ready.sort(key=lambda task: tasks.index(task))
        for task in ready:
            ordered.append(task)
            pending.remove(task)

    return ordered


def _period_accepted(metric, reporting_year):
    actual = normalize_period(metric.get("reporting_period"))
    selected = normalize_period(reporting_year)
    return actual not in (None, "", "NOTIDENTIFIED") and actual == selected


def _rag_sources(pages):
    return [
        {
            "filename": page.get("filename"),
            "page": page.get("page"),
            "text": page.get("text") or "",
            "source_type": "Uploaded document"
        }
        for page in pages
        if page.get("text")
    ]


class Orchestrator:
    def __init__(self, context):
        self.context = context
        self.task_results = {}

    def run(self):
        started = _now()
        workflow_id = uuid.uuid4().hex
        context = self.context
        plan = create_esg_execution_plan(
            has_documents=bool(context.get("files") or context.get("pages")),
            has_web_research=bool(context.get("research_question")),
            has_urls=bool(context.get("urls")),
            include_calculations=context.get("include_calculations", True),
            include_ai=context.get("include_ai", True),
            include_questionnaire=context.get("include_questionnaire", True)
        )
        executed = []

        for planned in _order_tasks(plan["tasks"]):
            record = self._execute(planned)
            executed.append(record)
            self.task_results[planned["task_id"]] = record["status"]
            if context.get("save_results", True):
                save_workflow_checkpoint(
                    workflow_id,
                    context.get("company"),
                    context.get("reporting_year"),
                    planned["task_id"],
                    record["status"],
                    record,
                )

        ended = _now()
        required_failed = any(
            task["required"] and task["status"] in {"Failed", "Skipped"}
            for task in executed
        )
        optional_problems = any(
            (not task["required"]) and task["status"] == "Failed"
            for task in executed
        )

        if required_failed:
            workflow_status = "Failed"
        elif optional_problems:
            workflow_status = "Completed with warnings"
        else:
            workflow_status = "Completed"

        outputs = context.get("outputs") or {}
        result = {
            "workflow_id": workflow_id,
            "workflow_name": plan["workflow_name"],
            "company": context.get("company"),
            "reporting_year": context.get("reporting_year"),
            "workflow_status": workflow_status,
            "started_at": started.isoformat(),
            "ended_at": ended.isoformat(),
            "duration_seconds": round(
                (ended - started).total_seconds(), 3
            ),
            "tasks": executed,
            "outputs": outputs,
            "summary": self._summary(outputs, executed)
        }

        LOGGER.info(
            "Workflow %s finished with status %s",
            workflow_id,
            workflow_status
        )
        return result

    def _blocked(self, planned):
        for dependency in planned["depends_on"]:
            status = self.task_results.get(dependency)
            if status != "Success":
                return dependency, status or "Missing"
        return None, None

    def _execute(self, planned):
        started = _now()
        record = {
            "task_id": planned["task_id"],
            "agent": planned["agent"],
            "description": planned["description"],
            "depends_on": planned["depends_on"],
            "required": planned["required"],
            "status": "Running",
            "started_at": started.isoformat(),
            "ended_at": None,
            "duration_seconds": None,
            "error": None,
            "input_summary": {},
            "output_summary": {}
        }

        blocked_by, blocked_status = self._blocked(planned)
        if blocked_by:
            record["status"] = "Skipped"
            record["error"] = (
                f"Skipped because {blocked_by} is {blocked_status}."
            )
            return self._finish(record, started)

        try:
            output = self._dispatch(planned["task_id"])
            status = output.get("status", "Success")
            if status not in {"Success", "Failed", "Skipped"}:
                status = "Success"
            record["status"] = status
            record["error"] = output.get("error")
            record["input_summary"] = output.get("input_summary") or {}
            record["output_summary"] = output.get("output_summary") or {
                key: value
                for key, value in output.items()
                if key not in {
                    "pages", "metrics", "brsr", "pdf_bytes", "results"
                }
            }
            if status == "Failed" and not record["error"]:
                record["error"] = output.get("message") or "Task failed."
        except Exception as error:
            LOGGER.exception("Task %s failed", planned["task_id"])
            record["status"] = "Failed"
            record["error"] = str(error)

        return self._finish(record, started)

    def _finish(self, record, started):
        ended = _now()
        record["ended_at"] = ended.isoformat()
        record["duration_seconds"] = round(
            (ended - started).total_seconds(), 3
        )
        LOGGER.info(
            "%s %s %s",
            record["agent"],
            record["task_id"],
            record["status"]
        )
        return record

    def _dispatch(self, task_id):
        handler = {
            "document_extraction": self._documents,
            "esg_identification": self._identify,
            "structured_extraction": self._structured,
            "ai_document_extraction": self._ai,
            "brsr_mapping": self._mapping,
            "evidence_retrieval": self._rag,
            "evidence_verification": self._verify,
            "conflict_detection": self._conflicts,
            "questionnaire_matching": self._questions,
            "web_research": self._research,
            "web_search": self._search,
            "web_scraping": self._scrape,
            "ghg_calculation": self._calculate,
            "compliance_check": self._compliance,
            "report_generation": self._report,
            "persist_results": self._persist
        }[task_id]
        return handler()

    def _outputs(self):
        self.context.setdefault("outputs", {})
        return self.context["outputs"]

    def _documents(self):
        files = self.context.get("files") or []
        extracted = extract_uploaded_documents(files)
        self._outputs()["pages"] = extracted["pages"]
        self._outputs()["documents"] = extracted["documents"]
        self._outputs()["extraction_errors"] = extracted["errors"]
        return {
            "status": extracted["status"],
            "error": (
                "; ".join(item["error"] for item in extracted["errors"])
                if extracted["status"] == "Failed" else None
            ),
            "input_summary": {"files": len(files)},
            "output_summary": {
                "pages": extracted["page_count"],
                "errors": len(extracted["errors"]),
                "ocr_required_pages": extracted["ocr_required_pages"]
            }
        }

    def _identify(self):
        identified = identify_indicators(self._outputs().get("pages"))
        self._outputs()["indicators"] = identified["indicators"]
        return {
            "status": "Success",
            "input_summary": {
                "pages": len(self._outputs().get("pages") or [])
            },
            "output_summary": {"indicators": identified["count"]}
        }

    def _structured(self):
        structured = extract_structured(self._outputs().get("pages"))
        self._outputs()["structured_metrics"] = structured["metrics"]
        return {
            "status": "Success",
            "input_summary": {
                "pages": len(self._outputs().get("pages") or [])
            },
            "output_summary": {"metrics": structured["count"]}
        }

    def _ai(self):
        if not self.context.get("include_ai", True):
            return {
                "status": "Skipped",
                "error": "AI extraction was not requested."
            }

        llm_status = get_llm_status()
        if llm_status.get("status") != "Configured":
            self._outputs()["ai_metrics"] = []
            return {
                "status": "Skipped",
                "error": (
                    "Gemini is not configured. Deterministic extraction "
                    "continued without AI extraction."
                ),
                "output_summary": {"metrics": 0}
            }

        extracted = extract_document_metrics(self._outputs().get("pages") or [])
        self._outputs()["ai_metrics"] = extracted["metrics"]
        self._outputs()["ai_errors"] = extracted["errors"]
        status = "Failed" if extracted["errors"] and not extracted["metrics"] else "Success"
        return {
            "status": status,
            "error": (
                extracted["errors"][0]["error"] if status == "Failed" else None
            ),
            "input_summary": {
                "pages": len(self._outputs().get("pages") or [])
            },
            "output_summary": {
                "metrics": extracted["total_metrics"],
                "errors": extracted["total_errors"],
                "pages_processed": min(
                    len([
                        page for page in self._outputs().get("pages") or []
                        if str(page.get("text") or "").strip()
                    ]),
                    8,
                ),
                "note": (
                    "AI values remain unverified until source evidence matches."
                )
            }
        }

    def _mapping(self):
        mapped = map_esg_metrics(self._outputs().get("structured_metrics"))
        self._outputs()["brsr"] = mapped["brsr"]
        self._outputs()["framework_crosswalk"] = mapped["framework_crosswalk"]
        self._outputs()["mapping_limitation"] = mapped["limitation"]
        return {
            "status": "Success",
            "input_summary": {
                "metrics": len(self._outputs().get("structured_metrics") or [])
            },
            "output_summary": {
                "mapped": mapped["mapped_count"],
                "unmapped": mapped["unmapped_count"],
                "limitation": mapped["limitation"]
            }
        }

    def _rag(self):
        pages = self._outputs().get("pages") or []
        indicators = {
            metric.get("indicator")
            for metric in self._outputs().get("structured_metrics") or []
            if metric.get("indicator")
        }
        queries = [
            f"{indicator} evidence"
            for indicator in sorted(indicators)
        ] or ["ESG sustainability evidence"]

        passages = []
        seen = set()
        for query in queries[:12]:
            retrieved = retrieve_evidence(query, _rag_sources(pages), top_k=3)
            for item in retrieved["results"]:
                key = (
                    item.get("source"),
                    str(item.get("page")),
                    item.get("chunk_id")
                )
                if key in seen:
                    continue
                seen.add(key)
                passages.append({
                    "query": query,
                    "source": item.get("source"),
                    "page": item.get("page"),
                    "passage": item.get("text"),
                    "text": item.get("text"),
                    "relevance_score": item.get("relevance_score"),
                    "tfidf_score": item.get("tfidf_score"),
                    "keyword_score": item.get("keyword_score"),
                    "matched_terms": item.get("matched_keywords"),
                    "method": "TF-IDF plus keyword matching"
                })

        self._outputs()["passages"] = passages
        return {
            "status": "Success",
            "input_summary": {"queries": len(queries)},
            "output_summary": {
                "passages": len(passages),
                "method": "TF-IDF plus keyword matching"
            }
        }

    def _verify(self):
        metrics = list(self._outputs().get("structured_metrics") or [])
        metrics.extend(self._outputs().get("ai_metrics") or [])
        reviewed = review_extracted_metrics(
            metrics,
            self._outputs().get("pages") or [],
            self.context.get("reporting_year")
        )
        self._outputs()["verification"] = reviewed["verification"]
        self._outputs()["verified_metrics"] = reviewed["verified_metrics"]
        return {
            "status": "Success",
            "input_summary": {"metrics": len(metrics)},
            "output_summary": {
                "verified": reviewed["verification"]["verified"],
                "partial": reviewed["verification"]["partial"],
                "failed": reviewed["verification"]["failed"]
            }
        }

    def _conflicts(self):
        reviewed = review_extracted_metrics(
            self._outputs().get("structured_metrics") or [],
            self._outputs().get("pages") or [],
            self.context.get("reporting_year")
        )
        self._outputs()["conflicts"] = reviewed["quality"]
        return {
            "status": "Success",
            "output_summary": {
                "conflicts": reviewed["quality"]["conflict_count"],
                "duplicates": reviewed["quality"]["duplicate_count"],
                "unit_mismatches": reviewed["quality"]["unit_mismatch_count"],
                "period_mismatches": reviewed["quality"]["period_mismatch_count"]
            }
        }

    def _questions(self):
        matched = match_questionnaire(
            self._outputs().get("structured_metrics") or [],
            self._outputs().get("passages") or [],
            self.context.get("reporting_year"),
            catalog=self.context.get("questionnaire_catalog"),
        )
        self._outputs()["questionnaire"] = matched
        return {
            "status": "Success",
            "output_summary": {
                "questions": matched["question_count"],
                "matched_for_review": matched["matched_for_review"],
                "missing": matched["missing"]
            }
        }

    def _research(self):
        try:
            result = research_esg_topic(self.context.get("research_question"))
        except Exception as error:
            return {
                "status": "Failed",
                "error": str(error),
                "output_summary": {
                    "note": "External research is optional and was not required."
                }
            }
        self._outputs()["research"] = result
        return {
            "status": "Success",
            "output_summary": {
                "sources": result.get("source_count"),
                "status": result.get("research_status")
            }
        }

    def _search(self):
        try:
            result = search_web(self.context.get("research_question"))
        except Exception as error:
            return {
                "status": "Failed",
                "error": str(error)
            }
        self._outputs()["web_search"] = result
        count = len(result) if isinstance(result, list) else result.get("count", 0)
        return {
            "status": "Success",
            "output_summary": {"results": count}
        }

    def _scrape(self):
        scraped = []
        errors = []
        for url in self.context.get("urls") or []:
            try:
                result = scrape_webpage(url)
                if result.get("status") == "Success":
                    scraped.append(result)
                else:
                    errors.append({
                        "url": url,
                        "error": result.get("message") or result.get("status")
                    })
            except Exception as error:
                errors.append({"url": url, "error": str(error)})
        self._outputs()["scraped_pages"] = scraped
        if scraped:
            return {
                "status": "Success",
                "output_summary": {
                    "pages": len(scraped),
                    "errors": len(errors)
                }
            }
        return {
            "status": "Failed",
            "error": errors[0]["error"] if errors else "No URL could be scraped."
        }

    def _calculate(self):
        verified_ai = [
            metric for metric in self._outputs().get("verified_metrics") or []
            if metric.get("extraction_method") == "Gemini AI"
        ]
        calculated = run_calculations(
            self._outputs().get("structured_metrics") or [],
            self.context.get("reporting_year"),
            self.context.get("company"),
            verified_ai_metrics=verified_ai,
            country=self.context.get("country", "India"),
            save_results=self.context.get("save_results", True)
        )
        self._outputs()["ghg"] = calculated
        assessment = calculated["assessment"]
        return {
            "status": "Success",
            "output_summary": {
                "calculated_records": len(
                    assessment.get("calculation_results") or []
                ),
                "failed_records": len(assessment.get("failed_records") or []),
                "assessment_status": assessment.get("status"),
                "scope_3_coverage": calculated["scope_3_coverage"],
                "factor_notice": calculated["factor_notice"]
            }
        }

    def _compliance(self):
        ghg = self._outputs().get("ghg") or {}
        records = (ghg.get("assessment") or {}).get("calculation_results") or []
        checked = check_compliance(
            self._outputs().get("structured_metrics") or [],
            records,
            self.context.get("reporting_year")
        )
        self._outputs()["compliance"] = checked["results"]
        self._outputs()["compliance_summary"] = {
            "fully_located": checked["fully_located"],
            "requirements": checked["requirements"],
            "coverage_ratio": checked["coverage_ratio"],
            "limitation": checked["limitation"]
        }
        return {
            "status": "Success",
            "output_summary": self._outputs()["compliance_summary"]
        }

    def _report(self):
        ghg = self._outputs().get("ghg") or {}
        records = (ghg.get("assessment") or {}).get("calculation_results") or []
        generated = generate_report(
            company=self.context.get("company"),
            reporting_year=self.context.get("reporting_year"),
            structured_data=self._outputs().get("structured_metrics"),
            brsr_data=self._outputs().get("brsr"),
            compliance_data=self._outputs().get("compliance"),
            conflict_result=self._outputs().get("conflicts"),
            ghg_records=records
        )
        self._outputs()["report"] = generated
        return {
            "status": "Success",
            "output_summary": {"pdf_bytes": generated["byte_size"]}
        }

    def _persist(self):
        reporting_year = self.context.get("reporting_year")
        verification_results = (
            self._outputs().get("verification") or {}
        ).get("results") or []

        verification_by_source = {}
        for metric, check in zip(
            self._outputs().get("structured_metrics") or [],
            verification_results,
        ):
            key = (
                str(metric.get("filename")),
                str(metric.get("page")),
                str(metric.get("indicator")),
            )
            verification_by_source[key] = check

        accepted = [
            {
                **metric,
                "status": (
                    verification_by_source.get(
                        (
                            str(metric.get("filename")),
                            str(metric.get("page")),
                            str(metric.get("indicator")),
                        ),
                        {},
                    ).get("verification_status")
                    or "Pending Human Review"
                ),
            }
            for metric in self._outputs().get("structured_metrics") or []
            if _period_accepted(metric, reporting_year)
        ]
        verified_ai = [
            metric for metric in self._outputs().get("verified_metrics") or []
            if metric.get("extraction_method") == "Gemini AI"
            and _period_accepted(metric, reporting_year)
        ]
        self._outputs()["accepted_evidence"] = accepted + verified_ai

        if not self.context.get("save_results", True):
            return {
                "status": "Skipped",
                "error": "Saving was turned off for this run.",
                "output_summary": {
                    "accepted_evidence": len(self._outputs()["accepted_evidence"])
                }
            }

        # The workflow id is assigned after tasks finish. Persistence stores
        # a provisional id that run() replaces by calling persist again
        # when save_during_tasks is false. See run_esg_workflow.
        return {
            "status": "Success",
            "output_summary": {
                "accepted_evidence": len(self._outputs()["accepted_evidence"]),
                "note": "Database save runs after the workflow id is assigned."
            }
        }

    def _summary(self, outputs, tasks):
        ghg = outputs.get("ghg") or {}
        assessment = ghg.get("assessment") or {}
        totals = {
            item.get("scope"): item.get("total_tonnes")
            for item in (assessment.get("aggregation") or {}).get("scope_totals") or []
            if item.get("emissions_basis") == "CO2e"
        }
        verification = outputs.get("verification") or {}
        questionnaire = outputs.get("questionnaire") or {}
        compliance = outputs.get("compliance_summary") or {}
        return {
            "documents": len(outputs.get("documents") or []),
            "pages": len(outputs.get("pages") or []),
            "indicators": len(outputs.get("indicators") or []),
            "structured_metrics": len(outputs.get("structured_metrics") or []),
            "verified": verification.get("verified", 0),
            "pending_reviews": (
                verification.get("partial", 0)
                + verification.get("failed", 0)
                + questionnaire.get("matched_for_review", 0)
            ),
            "missing_disclosures": questionnaire.get("missing", 0),
            "compliance_coverage": compliance.get("coverage_ratio"),
            "scope_1_tonnes": totals.get("Scope 1"),
            "scope_2_tonnes": totals.get("Scope 2"),
            "scope_3_tonnes": totals.get("Scope 3"),
            "scope_3_coverage": ghg.get("scope_3_coverage"),
            "successful_tasks": sum(
                1 for task in tasks if task["status"] == "Success"
            ),
            "failed_tasks": sum(
                1 for task in tasks if task["status"] == "Failed"
            ),
            "skipped_tasks": sum(
                1 for task in tasks if task["status"] == "Skipped"
            )
        }


def run_esg_workflow(
    company,
    reporting_year,
    files=None,
    research_question=None,
    urls=None,
    include_ai=True,
    include_calculations=True,
    include_questionnaire=True,
    save_results=True,
    country="India",
    report_directory="reports",
    questionnaire_catalog=None,
):
    """
    Run the planned ESG workflow and optionally persist the result.

    External research is used only when a question or URL is supplied.
    """

    if not str(company or "").strip():
        raise ValueError("Company name is required.")
    if not str(reporting_year or "").strip():
        raise ValueError("Reporting year is required.")

    orchestrator = Orchestrator({
        "company": company.strip(),
        "reporting_year": str(reporting_year),
        "files": files or [],
        "research_question": (research_question or "").strip() or None,
        "urls": [url.strip() for url in (urls or []) if str(url).strip()],
        "include_ai": include_ai,
        "include_calculations": include_calculations,
        "include_questionnaire": include_questionnaire,
        "save_results": save_results,
        "country": country,
        "questionnaire_catalog": questionnaire_catalog,
    })
    result = orchestrator.run()

    if save_results and result["workflow_status"] != "Failed":
        result["outputs"]["persistence"] = persist_workflow(
            result,
            report_directory=report_directory
        )
    elif save_results:
        result["outputs"]["persistence"] = {
            "status": "Not saved",
            "reason": "The workflow failed before results were accepted."
        }

    return result
