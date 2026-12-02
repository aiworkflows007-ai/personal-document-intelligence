"""Service layer for validating, storing, and extracting uploaded PDFs."""

from pathlib import Path
import re
import uuid

from fastapi import UploadFile
from fastapi.concurrency import run_in_threadpool

from app.core.config import Settings
from app.ingestion.pdf_extractor import PDFExtractionError, extract_pdf_text
from app.routes.schemas import DocumentUploadResponse, PageText

UPLOAD_CHUNK_SIZE_BYTES = 1024 * 1024  # 1 MiB
_SAFE_STEM_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")


class DocumentValidationError(Exception):
    """Raised when an uploaded file fails validation or PDF extraction."""


class DocumentTooLargeError(Exception):
    """Raised when an uploaded file exceeds the configured size limit."""


def sanitize_pdf_filename(raw_filename: str | None) -> str:
    """Validate and sanitize an uploaded PDF filename to prevent path traversal."""
    if not raw_filename or not raw_filename.strip():
        raise DocumentValidationError("Uploaded file must have a valid filename.")

    basename = Path(raw_filename.replace("\\", "/")).name.strip()
    if not basename or Path(basename).suffix.lower() != ".pdf":
        raise DocumentValidationError(
            "Unsupported file type. Only '.pdf' files are accepted."
        )

    raw_stem = Path(basename).stem
    safe_stem = _SAFE_STEM_PATTERN.sub("_", raw_stem).strip("._-") or "document"
    return f"{safe_stem}.pdf"


async def _stream_upload_to_disk(
    upload_file: UploadFile,
    destination: Path,
    max_size_bytes: int,
) -> int:
    """Write ``upload_file`` to ``destination`` in chunks, enforcing ``max_size_bytes``."""
    total_bytes = 0
    try:
        with destination.open("wb") as out_file:
            while chunk := await upload_file.read(UPLOAD_CHUNK_SIZE_BYTES):
                total_bytes += len(chunk)
                if total_bytes > max_size_bytes:
                    raise DocumentTooLargeError(
                        f"File exceeds maximum allowed upload size of {max_size_bytes} bytes."
                    )
                out_file.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    if total_bytes == 0:
        destination.unlink(missing_ok=True)
        raise DocumentValidationError("Uploaded PDF file is empty (0 bytes).")

    return total_bytes


async def save_and_extract_pdf(
    upload_file: UploadFile,
    settings: Settings,
) -> DocumentUploadResponse:
    """Persist an uploaded PDF safely, extract page text, and clean up on failure."""
    safe_filename = sanitize_pdf_filename(upload_file.filename)
    document_id = uuid.uuid4().hex
    stored_filename = f"{document_id}_{safe_filename}"
    destination = settings.upload_dir / stored_filename

    try:
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        file_size_bytes = await _stream_upload_to_disk(
            upload_file=upload_file,
            destination=destination,
            max_size_bytes=settings.max_upload_size_bytes,
        )

        extracted = await run_in_threadpool(extract_pdf_text, destination)
    except (DocumentTooLargeError, DocumentValidationError):
        destination.unlink(missing_ok=True)
        raise
    except PDFExtractionError as exc:
        destination.unlink(missing_ok=True)
        raise DocumentValidationError(str(exc)) from exc
    except OSError as exc:
        destination.unlink(missing_ok=True)
        raise DocumentValidationError(f"Failed to store uploaded PDF: {exc}") from exc
    finally:
        await upload_file.close()

    return DocumentUploadResponse(
        document_id=document_id,
        filename=safe_filename,
        stored_filename=stored_filename,
        file_size_bytes=file_size_bytes,
        total_pages=extracted["total_pages"],
        pages=[PageText(**page) for page in extracted["pages"]],
        status="success",
    )
