import io
import json
import os
import tempfile
import unittest

import fitz

from agents.orchestrator_agent import run_esg_workflow
from engines.accuracy_benchmarks import load_and_evaluate_benchmark
from engines.agent_registry import get_agent_registry
from engines.audit_store import (
    get_evidence_approvals,
    save_evidence_approval,
)


class SubmissionCapabilityTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        os.environ["ESG_DATABASE_PATH"] = os.path.join(
            self.tempdir.name,
            "submission.db",
        )

    def tearDown(self):
        os.environ.pop("ESG_DATABASE_PATH", None)
        self.tempdir.cleanup()

    def test_registry_contains_all_required_agents(self):
        registry = get_agent_registry()
        self.assertEqual(len(registry), 12)
        for required in (
            "orchestrator",
            "planner",
            "research",
            "web_search",
            "web_scraping",
            "document_extraction",
            "esg_mapping",
            "rag",
            "calculation",
            "compliance",
            "evidence_verification",
            "report_generation",
        ):
            self.assertIn(required, registry)

    def test_demo_benchmark_is_explicit_and_measurable(self):
        benchmark = load_and_evaluate_benchmark(
            "benchmarks/demo_ground_truth.json"
        )
        self.assertEqual(
            benchmark["extraction"]["extraction_accuracy"],
            1.0,
        )
        self.assertEqual(
            benchmark["questionnaire"]["auto_fill_accuracy"],
            1.0,
        )

    def test_custom_questionnaire_catalog_can_run(self):
        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text(
            (72, 72),
            "FY 2025-26. Purchased electricity was 125 kWh.",
        )
        pdf_bytes = io.BytesIO()
        pdf.save(pdf_bytes)
        pdf.close()

        class Uploaded:
            name = "custom.pdf"
            size = len(pdf_bytes.getvalue())

            def getvalue(self):
                return pdf_bytes.getvalue()

        catalog = [{
            "id": "custom-q1",
            "framework": "Custom",
            "reference": "Question 1",
            "text": "What electricity consumption was disclosed?",
            "indicators": ["Electricity Consumption"],
            "keywords": ["electricity", "consumption", "kwh"],
        }]
        result = run_esg_workflow(
            company="Fictional Demo Company",
            reporting_year="2026",
            files=[Uploaded()],
            include_ai=False,
            include_calculations=False,
            include_questionnaire=True,
            save_results=False,
            questionnaire_catalog=catalog,
        )
        questionnaire = result["outputs"]["questionnaire"]
        self.assertEqual(questionnaire["question_count"], 1)
        self.assertTrue(questionnaire["results"][0]["filename"])

    def test_approval_audit_record(self):
        save_evidence_approval(
            company="Fictional Demo Company",
            reporting_year="2026",
            question_id="custom-q1",
            indicator="Electricity Consumption",
            decision="Approve",
            reviewer="Demo Reviewer",
            comment="Source matches",
            workflow_id="fictional-workflow",
        )
        approvals = get_evidence_approvals(
            "Fictional Demo Company",
            "2026",
        )
        self.assertEqual(len(approvals), 1)
        self.assertEqual(approvals[0]["decision"], "Approve")


if __name__ == "__main__":
    unittest.main()
