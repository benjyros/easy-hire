"""Helpers for extracting text from candidate resume PDFs.

Resume PDFs come from candidates and are untrusted input. The matching flow
should still complete when extraction fails (encrypted, malformed, image-only
PDFs), so failures degrade to ``None`` rather than raising.
"""

import io

import pypdf


def extract_pdf_text(content: bytes) -> str | None:
    """Return the concatenated text of all PDF pages, or ``None`` on failure.

    Returns ``None`` when extraction raises any exception or yields an empty
    result after stripping whitespace. ``pypdf`` can raise a wide range of
    exception types (``PdfReadError``, ``PyCryptodomeNotAvailable``, encoding
    errors), so the body intentionally catches ``Exception``.
    """

    try:
        reader = pypdf.PdfReader(io.BytesIO(content))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return None

    if not text.strip():
        return None
    return text
