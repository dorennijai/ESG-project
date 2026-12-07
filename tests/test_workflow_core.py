import os
import tempfile
import unittest

from agents.orchestrator_agent import run_esg_workflow
from engines.compliance_checker import check_brsr_compliance
from engines.report_generator import generate_esg_report
from engines.structured_extractor import extract_structured_metrics
from engines.word_extractor import extract_word
from agents.evidence_verification_agent import verify_all_metrics


class WorkflowCoreTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        os.environ["ESG_DATABASE_PATH"] = os.path.join(
            self.tempdir.name,
            "test.db",
        )

    def tearDown(self):
        os.environ.pop("ESG_DATABASE_PATH", None)
        self.tempdir.cleanup()

    def test_structured_extraction_and_period_detection(self):
        pages = [{
            "filename": "demo.docx",
            "page": 1,
            "text": (
                "FY 2025-26. The company consumed 1250 kWh of "
                "purchased electricity and withdrew 40 kilolitres "
                "of water. It employed 100 people."
            ),
        }]
        metrics = extract_structured_metrics(pages)
        indicators = {metric["indicator"] for metric in metrics}
        self.assertIn("Electricity Consumption", indicators)
        self.assertIn("Water Withdrawal", indicators)
        self.assertIn("Total Employees", indicators)
        self.assertTrue(
            all(metric["reporting_period"] == "FY 2025-26" for metric in metrics)
        )

    def test_verification_of_supported_metric(self):
        pages = [{
            "filename": "demo.pdf",
            "page": 2,
            "text": "FY 2025-26 purchased electricity was 1250 kWh.",
        }]
        metrics = [{
            "indicator": "Electricity Consumption",
            "value": 1250,
            "unit": "kWh",
            "evidence": "purchased electricity 1250 kWh",
            "filename": "demo.pdf",
            "page": 2,
        }]
        result = verify_all_metrics(metrics, pages)
        self.assertEqual(result["total_checked"], 1)
        self.assertIn(
            result["results"][0]["verification_status"],
            {"Verified", "Partial Verification"},
        )

    def test_period_aware_compliance(self):
        metrics = [{
            "indicator": "Water Withdrawal",
            "value": 40,
            "unit": "kilolitres",
            "reporting_period": "FY 2025-26",
        }]
        result = check_brsr_compliance(
            metrics,
            reporting_year="2026",
        )
        water = next(
            item for item in result
            if item["requirement"] == "Water Withdrawal"
        )
        self.assertTrue(water["status"].startswith("Evidence Located"))

    def test_pdf_report_has_pdf_header(self):
        pdf_bytes = generate_esg_report(
            company="Fictional Demo Company",
            reporting_year="2026",
            structured_data=[],
            brsr_data=[],
            compliance_data=[],
            conflict_result={"conflicts": [], "conflict_count": 0},
            ghg_records=[],
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_orchestrator_runs_without_documents_as_failed_or_completed(self):
        result = run_esg_workflow(
            company="Fictional Demo Company",
            reporting_year="2026",
            files=[],
            include_ai=False,
            include_calculations=False,
            include_questionnaire=False,
            save_results=False,
        )
        self.assertIn("workflow_id", result)
        self.assertIn("tasks", result)
        self.assertTrue(result["tasks"])


if __name__ == "__main__":
    unittest.main()
