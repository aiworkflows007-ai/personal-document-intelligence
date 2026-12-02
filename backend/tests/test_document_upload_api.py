"""Automated API tests for FastAPI health and PDF upload endpoints."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pymupdf
import pytest

from app.core.config import Settings, get_settings
from app.main import create_app


def _build_pdf_bytes(page_texts: list[str | None]) -> bytes:
    """Create in-memory PDF bytes with one page per entry in ``page_texts``."""
    doc = pymupdf.open()
    try:
        for text in page_texts:
            page = doc.new_page()
            if text:
                page.insert_text((72, 72), text)
        return doc.tobytes()
    finally:
        doc.close()


@pytest.fixture
def upload_dir(tmp_path: Path) -> Path:
    path = tmp_path / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture
def client(upload_dir: Path) -> Generator[TestClient, None, None]:
    test_app = create_app()
    test_settings = Settings(upload_dir=upload_dir)
    test_app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(test_app) as test_client:
        yield test_client
    test_app.dependency_overrides.clear()


def test_root_and_health_endpoints(client: TestClient) -> None:
    root_response = client.get("/")
    assert root_response.status_code == 200
    assert "text/html" in root_response.headers["content-type"]
    assert "Personal Document Intelligence" in root_response.text

    info_response = client.get("/api/v1/info")
    assert info_response.status_code == 200
    assert info_response.json()["status"] == "ok"
    assert info_response.json()["docs"] == "/docs"

    health_response = client.get("/health")
    assert health_response.status_code == 200
    assert health_response.json()["status"] == "ok"
    assert health_response.json()["version"] == "0.1.0"


def test_upload_valid_multipage_pdf(client: TestClient, upload_dir: Path) -> None:
    pdf_bytes = _build_pdf_bytes(["First API page", "Second API page"])

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("quarterly_notes.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["filename"] == "quarterly_notes.pdf"
    assert payload["file_size_bytes"] == len(pdf_bytes)
    assert payload["total_pages"] == 2
    assert payload["pages"] == [
        {"page_number": 1, "text": "First API page"},
        {"page_number": 2, "text": "Second API page"},
    ]

    stored_path = upload_dir / payload["stored_filename"]
    assert stored_path.is_file()
    assert stored_path.read_bytes() == pdf_bytes


def test_upload_sanitizes_path_traversal_filename(
    client: TestClient, upload_dir: Path
) -> None:
    pdf_bytes = _build_pdf_bytes(["Safe storage"])

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("../../secret report?.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["filename"] == "secret_report.pdf"
    stored_files = list(upload_dir.iterdir())
    assert len(stored_files) == 1
    assert stored_files[0].parent == upload_dir


def test_upload_valid_blank_pdf(client: TestClient) -> None:
    pdf_bytes = _build_pdf_bytes([None])

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("blank.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["total_pages"] == 1
    assert payload["pages"] == [{"page_number": 1, "text": ""}]


def test_upload_wrong_extension_returns_400_without_saving(
    client: TestClient, upload_dir: Path
) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("notes.txt", b"Plain text", "text/plain")},
    )

    assert response.status_code == 400
    assert list(upload_dir.iterdir()) == []


def test_upload_zero_byte_pdf_returns_400_without_saving(
    client: TestClient, upload_dir: Path
) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()
    assert list(upload_dir.iterdir()) == []


def test_upload_corrupted_pdf_returns_400_and_cleans_up(
    client: TestClient, upload_dir: Path
) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "corrupt.pdf",
                b"%PDF-1.7\n%corrupted-binary-stream",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400
    assert list(upload_dir.iterdir()) == []


def test_upload_disguised_svg_as_pdf_returns_400_and_cleans_up(
    client: TestClient, upload_dir: Path
) -> None:
    svg_bytes = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        b'<text x="10" y="20">Not a PDF</text></svg>'
    )

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("disguised.pdf", svg_bytes, "application/pdf")},
    )

    assert response.status_code == 400
    assert list(upload_dir.iterdir()) == []


def test_upload_exceeding_max_size_returns_413_and_cleans_up(
    upload_dir: Path,
) -> None:
    test_app = create_app()
    small_limit_settings = Settings(upload_dir=upload_dir, max_upload_size_bytes=100)
    test_app.dependency_overrides[get_settings] = lambda: small_limit_settings
    pdf_bytes = _build_pdf_bytes(["Oversized test PDF payload"])

    with TestClient(test_app) as small_client:
        response = small_client.post(
            "/api/v1/documents/upload",
            files={"file": ("large.pdf", pdf_bytes, "application/pdf")},
        )

    assert len(pdf_bytes) > 100
    assert response.status_code == 413
    assert list(upload_dir.iterdir()) == []
