"""PDF text extraction utilities using PyMuPDF."""

from pathlib import Path
from typing import Any

import pymupdf


class PDFExtractionError(Exception):
    """Raised when a PDF file cannot be validated or extracted."""


def extract_pdf_text(file_path: str | Path) -> dict[str, Any]:
    """Extract text and 1-based page metadata from a PDF file.

    Args:
        file_path: Path to the target ``.pdf`` file.

    Returns:
        Dictionary containing ``filename``, ``total_pages``, ``pages``, and
        ``status`` (``"success"``).

    Raises:
        PDFExtractionError: If the file path is invalid, missing, not a regular
            file, has a non-``.pdf`` extension, is zero bytes, cannot be accessed,
            or is not a readable PDF document.
    """
    if file_path is None or (isinstance(file_path, str) and not file_path.strip()):
        raise PDFExtractionError("File path must not be empty.")

    try:
        path = Path(file_path)
    except TypeError as exc:
        raise PDFExtractionError(f"Invalid file path type: {exc}") from exc

    try:
        if not path.exists():
            raise PDFExtractionError(f"PDF file not found: {path}")

        if not path.is_file():
            raise PDFExtractionError(f"Path is not a regular file: {path}")

        if path.suffix.lower() != ".pdf":
            raise PDFExtractionError(
                f"Unsupported file extension '{path.suffix}': expected '.pdf'."
            )

        file_size = path.stat().st_size
    except OSError as exc:
        raise PDFExtractionError(
            f"Unable to access PDF file '{path}': {exc}"
        ) from exc

    if file_size == 0:
        raise PDFExtractionError(f"PDF file is empty (0 bytes): {path.name}")

    try:
        with pymupdf.open(path) as doc:
            if not doc.is_pdf:
                raise PDFExtractionError(
                    f"File is not a valid PDF document: {path.name}"
                )

            if doc.needs_pass:
                raise PDFExtractionError(
                    f"PDF file is password-protected and cannot be read: {path.name}"
                )

            pages: list[dict[str, Any]] = []
            for index, page in enumerate(doc, start=1):
                pages.append(
                    {
                        "page_number": index,
                        "text": page.get_text("text").strip(),
                    }
                )

            return {
                "filename": path.name,
                "total_pages": len(pages),
                "pages": pages,
                "status": "success",
            }
    except PDFExtractionError:
        raise
    except (
        pymupdf.EmptyFileError,
        pymupdf.FileDataError,
        OSError,
        RuntimeError,
        ValueError,
    ) as exc:
        raise PDFExtractionError(
            f"Failed to extract text from PDF '{path.name}': {exc}"
        ) from exc
