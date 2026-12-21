# =============================================================================
# Fichier: pdf_extractor.py
# Projet: Rivesli - Application de révision en français
# Description: Extraction du texte extrait depuis un fichier PDF uploadé.
# =============================================================================
from io import BytesIO

from pypdf import PdfReader

from ..core.config import settings
from ..core.exceptions import InvalidPdfError, PdfTooLongError, ScannedPdfError


def extract_text(data: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(data))
        pages = reader.pages
        if len(pages) > settings.max_pdf_pages:
            raise PdfTooLongError(
                f"Ce PDF contient {len(pages)} pages ; la limite est de {settings.max_pdf_pages} pages."
            )
        parts = [(page.extract_text() or "") for page in pages]
    except (InvalidPdfError, PdfTooLongError, ScannedPdfError):
        raise
    except Exception as exc:
        raise InvalidPdfError() from exc

    text = "\n".join(p.strip() for p in parts if p and p.strip()).strip()
    if not text:
        raise ScannedPdfError()
    if len(text) > settings.max_pdf_chars:
        raise PdfTooLongError(
            f"Ce PDF contient trop de texte ({len(text)} caractères) ; la limite est de "
            f"{settings.max_pdf_chars} caractères."
        )
    return text
