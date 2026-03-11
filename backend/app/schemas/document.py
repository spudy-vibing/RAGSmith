"""Document and Chunk schemas."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.document import ChunkType, FilingType


class DocumentCreate(BaseModel):
    """Schema for creating a document."""

    company_name: str
    ticker: str
    cik: str
    filing_type: FilingType
    filing_date: date
    period_of_report: Optional[date] = None
    accession_number: str
    url: Optional[str] = None
    raw_text: Optional[str] = None
    sections: Optional[dict] = None
    doc_metadata: Optional[dict] = None
    file_size: Optional[int] = None


class ChunkResponse(BaseModel):
    """Schema for chunk response."""

    id: str
    document_id: str
    chunk_index: int
    chunk_text: str
    chunk_tokens: int
    chunk_type: ChunkType
    section_name: Optional[str] = None
    parent_chunk_id: Optional[str] = None
    embedding_id: Optional[str] = None
    chunk_metadata: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    """Schema for document response."""

    id: str
    company_name: str
    ticker: str
    cik: str
    filing_type: FilingType
    filing_date: date
    period_of_report: Optional[date] = None
    accession_number: str
    url: Optional[str] = None
    sections: Optional[dict] = None
    doc_metadata: Optional[dict] = None
    file_size: Optional[int] = None
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    """Schema for paginated document list."""

    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    pages: int


class IngestRequest(BaseModel):
    """Schema for document ingestion request."""

    source_dir: str = Field(
        ..., description="Directory containing SEC filings to ingest"
    )
    tickers: Optional[list[str]] = Field(
        None, description="Filter by tickers (if None, process all)"
    )
    filing_types: Optional[list[FilingType]] = Field(
        None, description="Filter by filing types"
    )
    chunk_size: int = Field(default=512, ge=100, le=2000)
    chunk_overlap: int = Field(default=50, ge=0, le=200)
    embedding_model: str = Field(default="text-embedding-3-small")


class IngestResponse(BaseModel):
    """Schema for ingestion response."""

    task_id: str
    status: str
    documents_queued: int
    message: str
