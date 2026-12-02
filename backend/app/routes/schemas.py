"""Pydantic response schemas for HTTP routes."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response payload for service health checks."""

    status: Literal["ok"]
    app_name: str
    version: str


class PageText(BaseModel):
    """Extracted text for a single 1-based PDF page."""

    page_number: int
    text: str


class DocumentUploadResponse(BaseModel):
    """Response payload returned after storing and extracting an uploaded PDF."""

    document_id: str
    filename: str
    stored_filename: str
    file_size_bytes: int
    total_pages: int
    pages: list[PageText]
    status: Literal["success"]
