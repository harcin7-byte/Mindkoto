
from io import BytesIO
from pypdf import PdfReader


def extract_pdf_content(file_bytes: bytes) -> dict:
    """
    Extract text from a PDF while preserving page numbers.
    """

    try:
        pdf_stream = BytesIO(file_bytes)
        reader = PdfReader(pdf_stream)

        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")

        pages = []
        full_text = []

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""

            pages.append({
                "page_number": page_number,
                "text": text.strip()
            })

            if text.strip():
                full_text.append(text.strip())

        extracted_text = "\n\n".join(full_text)

        return {
            "success": True,
            "total_pages": len(reader.pages),
            "extracted_pages": len(full_text),
            "full_text": extracted_text,
            "pages": pages,
            "message": (
                "PDF extracted successfully."
                if extracted_text.strip()
                else "No selectable text found. OCR is required for scanned PDFs."
            )
        }

    except Exception as e:
        raise ValueError(f"PDF extraction failed: {str(e)}")
