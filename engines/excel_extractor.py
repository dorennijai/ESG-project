
from io import BytesIO
from openpyxl import load_workbook


def extract_excel(uploaded_file):
    """
    Extract data from every sheet in an Excel workbook.
    Preserve filename, sheet name and row number.
    """

    extracted_sheets = []

    try:
        excel_bytes = BytesIO(uploaded_file.getvalue())

        workbook = load_workbook(
            excel_bytes,
            data_only=False,
            read_only=True
        )

        for sheet in workbook.worksheets:

            extracted_rows = []

            for row_number, row in enumerate(
                sheet.iter_rows(values_only=True),
                start=1
            ):

                values = [
                    str(value).strip() if value is not None
                    else ""
                    for value in row
                ]

                if any(values):
                    row_text = " | ".join(values)

                    extracted_rows.append(
                        f"Row {row_number}: {row_text}"
                    )

            extracted_sheets.append({
                "filename": uploaded_file.name,
                "page": sheet.title,
                "text": "\n".join(extracted_rows)
            })

        workbook.close()

        return extracted_sheets

    except Exception as error:
        raise ValueError(
            f"Could not read Excel file "
            f"{uploaded_file.name}: {error}"
        )
