"""Tests for PDF text extraction under backend/app/ingestion/pdf_extractor.py."""

from pathlib import Path

import pymupdf
import pytest

from app.ingestion.pdf_extractor import PDFExtractionError, extract_pdf_text


def _create_pdf(path: Path, page_texts: list[str | None]) -> Path:
    """Create a PDF at ``path`` with one page per entry in ``page_texts``.

    Passing ``None`` (or ``""``) creates a blank page with no text.
    """
    doc = pymupdf.open()
    try:
        for text in page_texts:
            page = doc.new_page()
            if text:
                page.insert_text((72, 72), text)
        doc.save(path)
    finally:
        doc.close()
    return path


def test_extract_single_page_pdf(tmp_path: Path) -> None:
    pdf_path = _create_pdf(tmp_path / "sample.pdf", ["First page content"])

    result = extract_pdf_text(pdf_path)

    assert result["filename"] == "sample.pdf"
    assert result["total_pages"] == 1
    assert result["status"] == "success"
    assert len(result["pages"]) == 1
    assert result["pages"][0]["page_number"] == 1
    assert result["pages"][0]["text"].strip() == "First page content"


def test_extract_three_page_pdf_and_one_based_page_numbering(tmp_path: Path) -> None:
    expected_texts = [
        "Page one body",
        "Page two body",
        "Page three body",
    ]
    pdf_path = _create_pdf(tmp_path / "three_pages.pdf", expected_texts)

    result = extract_pdf_text(pdf_path)

    assert result["filename"] == "three_pages.pdf"
    assert result["total_pages"] == 3
    assert result["status"] == "success"
    assert len(result["pages"]) == 3
    assert [page["page_number"] for page in result["pages"]] == [1, 2, 3]
    for idx, expected in enumerate(expected_texts):
        assert result["pages"][idx]["text"].strip() == expected


def test_extract_returns_basename_not_full_path(tmp_path: Path) -> None:
    nested_dir = tmp_path / "nested" / "folder"
    nested_dir.mkdir(parents=True)
    pdf_path = _create_pdf(nested_dir / "quarterly_report.pdf", ["Summary"])

    result = extract_pdf_text(pdf_path)

    assert result["filename"] == "quarterly_report.pdf"
    assert "/" not in result["filename"]


def test_extract_valid_blank_pdf_returns_success_with_empty_text(tmp_path: Path) -> None:
    pdf_path = _create_pdf(tmp_path / "blank.pdf", [None])

    result = extract_pdf_text(pdf_path)

    assert result["filename"] == "blank.pdf"
    assert result["total_pages"] == 1
    assert result["status"] == "success"
    assert result["pages"] == [{"page_number": 1, "text": ""}]


def test_extract_pdf_with_blank_middle_page(tmp_path: Path) -> None:
    pdf_path = _create_pdf(
        tmp_path / "mixed_blank.pdf",
        ["Opening page", None, "Closing page"],
    )

    result = extract_pdf_text(pdf_path)

    assert result["filename"] == "mixed_blank.pdf"
    assert result["total_pages"] == 3
    assert result["status"] == "success"
    assert [page["page_number"] for page in result["pages"]] == [1, 2, 3]
    assert result["pages"][0]["text"].strip() == "Opening page"
    assert result["pages"][1]["text"].strip() == ""
    assert result["pages"][2]["text"].strip() == "Closing page"


def test_extract_missing_file_raises_error(tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.pdf"

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(missing_path)


def test_extract_wrong_extension_raises_error(tmp_path: Path) -> None:
    txt_path = tmp_path / "notes.txt"
    txt_path.write_text("This is plain text, not a PDF.", encoding="utf-8")

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(txt_path)


def test_extract_zero_byte_pdf_raises_error(tmp_path: Path) -> None:
    empty_path = tmp_path / "empty.pdf"
    empty_path.write_bytes(b"")

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(empty_path)


def test_extract_corrupted_pdf_raises_error(tmp_path: Path) -> None:
    corrupt_path = tmp_path / "corrupted.pdf"
    corrupt_path.write_bytes(b"%PDF-1.7\n%corrupted-unreadable-stream-data")

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(corrupt_path)


@pytest.mark.parametrize("raw_path", ["", "   ", "\t\n"])
def test_extract_empty_or_whitespace_path_raises_error(raw_path: str) -> None:
    with pytest.raises(PDFExtractionError, match="must not be empty"):
        extract_pdf_text(raw_path)


def test_extract_disguised_non_pdf_raises_error(tmp_path: Path) -> None:
    disguised_path = tmp_path / "disguised.pdf"
    disguised_path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        '<text x="10" y="20">Not a PDF</text></svg>',
        encoding="utf-8",
    )

    with pytest.raises(PDFExtractionError, match="not a valid PDF document"):
        extract_pdf_text(disguised_path)


def test_extract_oserror_converted_to_pdf_extraction_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf_path = _create_pdf(tmp_path / "unreadable.pdf", ["Hidden text"])

    def fail_stat(self: Path, *args: object, **kwargs: object) -> object:
        raise PermissionError("Permission denied")

    monkeypatch.setattr(Path, "stat", fail_stat)

    with pytest.raises(PDFExtractionError, match="Unable to access PDF file"):
        extract_pdf_text(pdf_path)
