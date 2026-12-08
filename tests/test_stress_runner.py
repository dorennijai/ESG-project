import io
import tempfile
import unittest

import fitz

from agents.orchestrator_agent import run_esg_workflow


class StressRunnerTest(unittest.TestCase):
    def test_ten_document_workflow_batch_completes_without_crash(self):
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
            def __init__(self, index):
                self.name = f"fictional-{index}.pdf"
                self.size = len(pdf_bytes.getvalue())

            def getvalue(self):
                return pdf_bytes.getvalue()

        completed = 0
        for index in range(10):
            result = run_esg_workflow(
                company=f"Fictional Company {index}",
                reporting_year="2026",
                files=[Uploaded(index)],
                include_ai=False,
                include_calculations=True,
                include_questionnaire=False,
                save_results=False,
            )
            if result["workflow_status"] in ("Completed", "Completed with warnings"):
                completed += 1

        self.assertEqual(completed, 10)


if __name__ == "__main__":
    unittest.main()
