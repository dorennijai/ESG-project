import io
import json
import os
import tempfile
import unittest
from PIL import Image

import fitz
from docx import Document
from openpyxl import Workbook

from agents.orchestrator_agent import run_esg_workflow
from engines.activity_preparation import prepare_ghg_activities
from engines.conflict_detector import review_metric_quality
from engines.document_extractor import extract_pdf
from engines.excel_extractor import extract_excel
from engines.word_extractor import extract_word
from engines.ghg_engine import calculate_ghg_emissions
from agents.rag_agent import retrieve_evidence
from engines.unit_converter import convert_activity_unit
from engines.emission_factor_registry import get_emission_factor
from engines.database_backup import backup_database
from engines.evidence_register import initialize_database
from engines.ghg_results_store import get_ghg_results
from engines.agent_registry import get_agent_registry
from engines.accuracy_benchmarks import load_and_evaluate_benchmark
from engines.audit_store import (
    get_evidence_approvals,
    save_evidence_approval,
)
from agents.web_scraping_agent import validate_url


class UploadedDocument:
    def __init__(self, name, content):
        self.name = name
        self.size = len(content)
        self._content = content

    def getvalue(self):
        return self._content


class EngineAndSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        os.environ["ESG_DATABASE_PATH"] = os.path.join(
            self.tempdir.name,
            "test.db",
        )

    def tearDown(self):
        os.environ.pop("ESG_DATABASE_PATH", None)
        self.tempdir.cleanup()

    def test_pdf_excel_and_word_extraction(self):
        pdf_bytes = io.BytesIO()
        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text((72, 72), "FY 2025-26 purchased electricity was 125 kWh.")
        pdf.save(pdf_bytes)
        pdf.close()
        pdf_file = UploadedDocument("demo.pdf", pdf_bytes.getvalue())
        pdf_pages = extract_pdf(pdf_file)
        self.assertEqual(len(pdf_pages), 1)
        self.assertIn("125 kWh", pdf_pages[0]["text"])

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Metrics"
        sheet.append(["Indicator", "Value", "Unit"])
        sheet.append(["Water Withdrawal", "40", "kilolitres"])
        workbook_bytes = io.BytesIO()
        workbook.save(workbook_bytes)
        excel_pages = extract_excel(
            UploadedDocument("demo.xlsx", workbook_bytes.getvalue())
        )
        self.assertEqual(excel_pages[0]["page"], "Metrics")
        self.assertIn("40", excel_pages[0]["text"])

        word = Document()
        word.add_paragraph("FY 2025-26. Diesel consumed by company vehicles 100 litres.")
        word_bytes = io.BytesIO()
        word.save(word_bytes)
        word_pages = extract_word(
            UploadedDocument("demo.docx", word_bytes.getvalue())
        )
        self.assertTrue(word_pages)
        self.assertIn("Diesel", word_pages[0]["text"])

    def test_rag_retrieval_preserves_source_references(self):
        result = retrieve_evidence(
            "electricity consumption",
            [{
                "filename": "demo.pdf",
                "page": 3,
                "text": "FY 2025-26 purchased electricity was 125 kWh.",
                "source_type": "Uploaded document",
            }],
            top_k=3,
        )
        self.assertTrue(result["results"])
        self.assertEqual(result["results"][0]["source"], "demo.pdf")
        self.assertEqual(result["results"][0]["page"], 3)

    def test_conflict_and_period_quality_review(self):
        result = review_metric_quality(
            [
                {
                    "indicator": "Water Withdrawal",
                    "value": 40,
                    "unit": "kilolitres",
                    "reporting_period": "FY 2024-25",
                    "filename": "old.pdf",
                    "page": 1,
                    "evidence": "old evidence",
                },
                {
                    "indicator": "Water Withdrawal",
                    "value": 41,
                    "unit": "kilolitres",
                    "reporting_period": "FY 2024-25",
                    "filename": "new.pdf",
                    "page": 2,
                    "evidence": "new evidence",
                },
            ],
            reporting_year="2026",
        )
        self.assertEqual(result["conflict_count"], 1)
        self.assertEqual(result["period_mismatch_count"], 2)

    def test_ghg_calculation_and_unit_conversion(self):
        converted = convert_activity_unit(2, "MWh", "kWh")
        self.assertEqual(converted["converted_value"], 2000)

        result = calculate_ghg_emissions(
            indicator="Electricity Consumption",
            activity_value=125,
            activity_unit="kWh",
            country="India",
            reporting_year="2026",
            scope="Scope 2",
        )
        self.assertEqual(result["emissions_kg"], 62.5)
        self.assertEqual(result["emissions_tonnes"], 0.0625)

        preparation = prepare_ghg_activities(
            [{
                "indicator": "Electricity Consumption",
                "value": 125,
                "unit": "kWh",
                "reporting_period": "FY 2025-26",
                "filename": "demo.pdf",
                "page": 1,
                "evidence": "Purchased electricity was 125 kWh.",
            }],
            reporting_year="2026",
        )
        self.assertEqual(len(preparation["activity_records"]), 1)

    def test_configured_emission_factor_is_accepted_with_provenance(self):
        factor_path = os.path.join(self.tempdir.name, "factors.json")
        with open(factor_path, "w", encoding="utf-8") as handle:
            json.dump([{
                "activity": "Electricity Consumption",
                "factor": 0.25,
                "activity_unit": "kWh",
                "factor_unit": "kgCO2e per kWh",
                "factor_basis": "CO2e",
                "country": "India",
                "year": "2026",
                "source": "Organization-reviewed factor",
                "version": "reviewed-1"
            }], handle)

        os.environ["ESG_EMISSION_FACTORS_JSON"] = factor_path
        factor = get_emission_factor(
            activity="Electricity Consumption",
            country="India",
            year="2026",
        )
        os.environ.pop("ESG_EMISSION_FACTORS_JSON", None)

        self.assertEqual(factor["factor"], 0.25)
        self.assertEqual(factor["source"], "Organization-reviewed factor")

    def test_dynamic_registry_and_demo_benchmark(self):
        registry = get_agent_registry()
        self.assertEqual(len(registry), 12)
        self.assertIn("orchestrator", registry)

        benchmark = load_and_evaluate_benchmark(
            os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "benchmarks",
                "demo_ground_truth.json",
            )
        )
        self.assertEqual(
            benchmark["extraction"]["extraction_accuracy"],
            1.0,
        )
        self.assertEqual(
            benchmark["questionnaire"]["auto_fill_accuracy"],
            1.0,
        )

    def test_human_approval_is_persisted(self):
        approval_id = save_evidence_approval(
            company="Fictional Demo Company",
            reporting_year="2026",
            question_id="brsr-p6-i1",
            indicator="Electricity Consumption",
            decision="Approve",
            reviewer="Test Reviewer",
            comment="Verified against source",
            workflow_id="test-workflow",
        )
        approvals = get_evidence_approvals(
            "Fictional Demo Company",
            "2026",
        )
        self.assertTrue(approval_id)
        self.assertTrue(approvals)

    def test_ssrf_url_validation_rejects_private_targets(self):
        with self.assertRaises(ValueError):
            validate_url("http://127.0.0.1/admin")
        with self.assertRaises(ValueError):
            validate_url("http://localhost/report")
        with self.assertRaises(ValueError):
            validate_url("file:///tmp/report.pdf")

    def test_scanned_pdf_uses_safe_graceful_fallback(self):
        pdf_bytes = io.BytesIO()
        pdf = fitz.open()
        pdf.new_page()
        pdf.save(pdf_bytes)
        pdf.close()

        pages = extract_pdf(
            UploadedDocument("scanned-demo.pdf", pdf_bytes.getvalue())
        )
        self.assertEqual(len(pages), 1)
        self.assertTrue(pages[0]["requires_ocr"])
        self.assertIn("OCR", pages[0]["extraction_note"])

    def test_scanned_image_pdf_is_ocr_readable(self):
        image = Image.new("RGB", (900, 300), "white")
        from PIL import ImageDraw
        draw = ImageDraw.Draw(image)
        draw.text((50, 120), "FY 2025-26 purchased electricity was 125 kWh", fill="black")

        image_bytes = io.BytesIO()
        image.save(image_bytes, format="PNG")

        pdf = fitz.open()
        page = pdf.new_page(width=900, height=300)
        page.insert_image(
            fitz.Rect(0, 0, 900, 300),
            stream=image_bytes.getvalue(),
        )
        pdf_bytes = io.BytesIO()
        pdf.save(pdf_bytes)
        pdf.close()

        pages = extract_pdf(
            UploadedDocument("scanned-text-demo.pdf", pdf_bytes.getvalue())
        )
        if pages[0]["requires_ocr"]:
            self.skipTest("Tesseract OCR binary was unavailable")
        self.assertIn("125", pages[0]["text"])

    def test_database_backup_creates_nonempty_file(self):
        initialize_database()
        backup_path = backup_database(
            os.path.join(self.tempdir.name, "backups")
        )
        self.assertTrue(os.path.isfile(backup_path))
        self.assertGreater(os.path.getsize(backup_path), 0)

    def test_save_off_does_not_persist_ghg_results(self):
        pdf_bytes = io.BytesIO()
        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text(
            (72, 72),
            "FY 2025-26. Purchased electricity was 125 kWh.",
        )
        pdf.save(pdf_bytes)
        pdf.close()

        run_esg_workflow(
            company="No Persistence Fictional Company",
            reporting_year="2026",
            files=[UploadedDocument("demo.pdf", pdf_bytes.getvalue())],
            include_ai=False,
            include_calculations=True,
            include_questionnaire=False,
            save_results=False,
        )

        records = get_ghg_results(
            company="No Persistence Fictional Company",
            reporting_year="2026",
        )
        self.assertEqual(records, [])

    def test_pdf_orchestrator_integration(self):
        pdf_bytes = io.BytesIO()
        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text(
            (72, 72),
            "FY 2025-26. Purchased electricity was 125 kWh. "
            "Total water withdrawal was 40 kilolitres.",
        )
        pdf.save(pdf_bytes)
        pdf.close()

        result = run_esg_workflow(
            company="Fictional Demo Company",
            reporting_year="2026",
            files=[UploadedDocument("demo.pdf", pdf_bytes.getvalue())],
            include_ai=False,
            include_calculations=True,
            include_questionnaire=True,
            save_results=False,
        )
        self.assertIn(result["workflow_status"], {
            "Completed",
            "Completed with warnings",
        })
        outputs = result["outputs"]
        self.assertEqual(len(outputs["pages"]), 1)
        self.assertGreaterEqual(len(outputs["structured_metrics"]), 2)
        self.assertTrue(outputs["report"]["pdf_bytes"].startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
