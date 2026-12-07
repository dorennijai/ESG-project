
from docx import Document
from io import BytesIO


def extract_word(uploaded_file):
    """
    Extract paragraphs and tables from a Word document.
    Preserve filename and content location.
    """

    extracted_sections = []

    try:
        word_bytes = BytesIO(uploaded_file.getvalue())
        document = Document(word_bytes)

        # Extract paragraphs
        for paragraph_number, paragraph in enumerate(
            document.paragraphs,
            start=1
        ):

            text = paragraph.text.strip()

            if text:
                extracted_sections.append({
                    "filename": uploaded_file.name,
                    "page": f"Paragraph {paragraph_number}",
                    "text": text
                })

        # Extract tables
        for table_number, table in enumerate(
            document.tables,
            start=1
        ):

            for row_number, row in enumerate(
                table.rows,
                start=1
            ):

                values = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                row_text = " | ".join(values)

                if row_text.strip():
                    extracted_sections.append({
                        "filename": uploaded_file.name,
                        "page": (
                            f"Table {table_number}, "
                            f"Row {row_number}"
                        ),
                        "text": row_text
                    })

        return extracted_sections

    except Exception as error:
        raise ValueError(
            f"Could not read Word file "
            f"{uploaded_file.name}: {error}"
        )
