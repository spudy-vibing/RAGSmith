"""Document management endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.document import Document, FilingType
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    IngestRequest,
    IngestResponse,
)

router = APIRouter(prefix="/documents")


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    ticker: Optional[str] = None,
    filing_type: Optional[FilingType] = None,
    db: AsyncSession = Depends(get_db),
):
    """List documents with optional filtering."""
    # Build query
    query = select(Document)

    if ticker:
        query = query.where(Document.ticker == ticker.upper())
    if filing_type:
        query = query.where(Document.filing_type == filing_type)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Add pagination and ordering
    query = query.order_by(Document.filing_date.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    # Execute
    result = await db.execute(query)
    documents = result.scalars().all()

    # Get chunk counts
    items = []
    for doc in documents:
        chunk_count_query = select(func.count()).where(
            Document.id == doc.id
        ).select_from(Document).join(Document.chunks)
        chunk_count = await db.scalar(chunk_count_query) or 0

        items.append(
            DocumentResponse(
                id=doc.id,
                company_name=doc.company_name,
                ticker=doc.ticker,
                cik=doc.cik,
                filing_type=doc.filing_type,
                filing_date=doc.filing_date,
                period_of_report=doc.period_of_report,
                accession_number=doc.accession_number,
                url=doc.url,
                sections=doc.sections,
                metadata=doc.metadata,
                file_size=doc.file_size,
                chunk_count=chunk_count,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
        )

    pages = (total + page_size - 1) // page_size

    return DocumentListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific document by ID."""
    query = select(Document).where(Document.id == document_id)
    result = await db.execute(query)
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Get chunk count
    chunk_count_query = select(func.count()).where(
        Document.id == document.id
    ).select_from(Document).join(Document.chunks)
    chunk_count = await db.scalar(chunk_count_query) or 0

    return DocumentResponse(
        id=document.id,
        company_name=document.company_name,
        ticker=document.ticker,
        cik=document.cik,
        filing_type=document.filing_type,
        filing_date=document.filing_date,
        period_of_report=document.period_of_report,
        accession_number=document.accession_number,
        url=document.url,
        sections=document.sections,
        metadata=document.metadata,
        file_size=document.file_size,
        chunk_count=chunk_count,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(
    request: IngestRequest,
    db: AsyncSession = Depends(get_db),
):
    """Start document ingestion from a directory."""
    # TODO: Implement async ingestion with Celery
    # For now, return a placeholder
    return IngestResponse(
        task_id="placeholder",
        status="queued",
        documents_queued=0,
        message="Ingestion endpoint placeholder - will be implemented with Celery",
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a document and its chunks."""
    query = select(Document).where(Document.id == document_id)
    result = await db.execute(query)
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    await db.delete(document)
    await db.commit()

    return {"status": "deleted", "id": document_id}
