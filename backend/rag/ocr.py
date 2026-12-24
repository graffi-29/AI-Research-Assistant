import os
import shutil
from pathlib import Path

try:
    import fitz
except ImportError:  # pragma: no cover
    fitz = None

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


def _has_tesseract():
    return bool(
        shutil.which("tesseract")
        or os.getenv("TESSERACT_CMD")
    )


def _extract_with_pymupdf(file_path):
    if fitz is None:
        return ""

    try:
        document = fitz.open(file_path)
        pages = []
        for page in document:
            page_text = page.get_text()
            if page_text:
                pages.append(page_text)
        document.close()
        return "\n\n".join(pages)
    except Exception:
        return ""


def _extract_with_ocr(file_path):
    if pytesseract is None or Image is None:
        return ""

    if not _has_tesseract():
        return ""

    try:
        if fitz is None:
            return ""

        document = fitz.open(file_path)
        pages = []

        for page_number in range(len(document)):
            page = document[page_number]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            page_text = pytesseract.image_to_string(image)
            if page_text:
                pages.append(page_text.strip())

        document.close()
        return "\n\n".join(pages)
    except Exception:
        return ""


def extract_pdf_text(file_path):
    """
    Extract text from a PDF using PyMuPDF first, then OCR as a fallback.
    """

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    text = _extract_with_pymupdf(str(path))
    if text and text.strip():
        return text.strip()

    ocr_text = _extract_with_ocr(str(path))
    if ocr_text and ocr_text.strip():
        return ocr_text.strip()

    return ""
