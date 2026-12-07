"""Document extraction agent for PDF, Excel and Word uploads."""

import logging

from engines.document_extractor import extract_pdf
from engines.esg_identifier import identify_esg_indicators
from engines.excel_extractor import extract_excel
from engines.structured_extractor import extract_structured_metrics
from engines.word_extractor import extract_word


LOGGER = logging.getLogger("esg.document_extraction")


def extract_uploaded_documents(files):
    """
    Extract every uploaded document.

    A scanned PDF page is flagged when no text can be read.
    OCR is not applied.
    """

    pages = []
    errors = []
    documents = []

    for uploaded_file in files or []:
        name = getattr(uploaded_file, "name", "Unknown")
        try:
            lowered = name.lower()
            if lowered.endswith(".pdf"):
                extracted = extract_pdf(uploaded_file)
            elif lowered.endswith(".xlsx"):
                extracted = extract_excel(uploaded_file)
            elif lowered.endswith(".docx"):
                extracted = extract_word(uploaded_file)
            else:
                raise ValueError(
                    "Unsupported file type. Use PDF, XLSX or DOCX."
                )

            for page in extracted:
                page.setdefault("character_count", len(page.get("text") or ""))
                page.setdefault("requires_ocr", False)
                page.setdefault("extraction_note", None)
                pages.append(page)

            requires_ocr = any(page.get("requires_ocr") for page in extracted)
            documents.append({
                "filename": name,
                "page_count": len(extracted),
                "characters": sum(
                    len(page.get("text") or "") for page in extracted
                ),
                "requires_ocr": requires_ocr,
                "extraction_error": (
                    "One or more pages have no extractable text and require OCR."
                    if requires_ocr else None
                )
            })
            LOGGER.info("Extracted %s pages from %s", len(extracted), name)

        except Exception as error:
            message = f"Could not extract {name}: {error}"
            LOGGER.exception(message)
            errors.append({
                "filename": name,
                "error": str(error)
            })
            documents.append({
                "filename": name,
                "page_count": 0,
                "characters": 0,
                "requires_ocr": False,
                "extraction_error": str(error)
            })

    if not pages and errors:
        status = "Failed"
    elif errors:
        status = "Success"
    elif pages:
        status = "Success"
    else:
        status = "Failed"

    return {
        "agent": "Document Extraction Agent",
        "responsibility": "Extract text from uploaded documents",
        "status": status,
        "pages": pages,
        "documents": documents,
        "errors": errors,
        "page_count": len(pages),
        "ocr_required_pages": sum(
            1 for page in pages if page.get("requires_ocr")
        )
    }


def identify_indicators(pages):
    indicators = identify_esg_indicators(pages or [])
    return {
        "agent": "Document Extraction Agent",
        "responsibility": "Identify ESG evidence lines",
        "status": "Success",
        "indicators": indicators,
        "count": len(indicators)
    }


def extract_structured(pages):
    metrics = extract_structured_metrics(pages or [])
    return {
        "agent": "Document Extraction Agent",
        "responsibility": "Extract structured ESG metrics",
        "status": "Success",
        "metrics": metrics,
        "count": len(metrics)
    }
