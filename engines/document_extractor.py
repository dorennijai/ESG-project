
import fitz  # PyMuPDF


def extract_pdf(uploaded_file):
    """
    Extract text from each page of an uploaded PDF.
    Returns text with source filename and page number.
    """

    extracted_pages = []

    try:
        pdf_bytes = uploaded_file.getvalue()

        with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
            for page_number, page in enumerate(pdf, start=1):

                text = page.get_text("text").strip()
                image_count = len(page.get_images())
                requires_ocr = not text

                extracted_pages.append({
                    "filename": uploaded_file.name,
                    "page": page_number,
                    "text": text,
                    "character_count": len(text),
                    "image_count": image_count,
                    "requires_ocr": requires_ocr,
                    "extraction_note": (
                        "No extractable text. This page looks scanned "
                        "and requires OCR, which is not enabled."
                        if requires_ocr else None
                    )
                })

        return extracted_pages

    except Exception as error:
        raise ValueError(
            f"Could not read {uploaded_file.name}: {error}"
        )
