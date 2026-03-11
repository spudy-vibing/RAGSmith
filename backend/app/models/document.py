"""Document and Chunk models."""

import enum
from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FilingType(str, enum.Enum):
    """SEC filing types."""

    FORM_10K = "10-K"
    FORM_10Q = "10-Q"
    FORM_8K = "8-K"


class ChunkType(str, enum.Enum):
    """Chunking strategy types."""

    FIXED = "fixed"
    SEMANTIC = "semantic"
    SECTION = "section"
    HIERARCHICAL = "hierarchical"


class Document(Base):
    """SEC filing document."""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    cik: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    filing_type: Mapped[FilingType] = mapped_column(
        Enum(FilingType), nullable=False, index=True
    )
    filing_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    period_of_report: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    accession_number: Mapped[str] = mapped_column(String(25), nullable=False, unique=True)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    processed_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sections: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    doc_metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    chunks: Mapped[list["Chunk"]] = relationship(
        "Chunk", back_populates="document", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Document {self.ticker} {self.filing_type.value} {self.filing_date}>"


class Chunk(Base):
    """Document chunk for RAG retrieval."""

    __tablename__ = "chunks"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    document_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_type: Mapped[ChunkType] = mapped_column(
        Enum(ChunkType), nullable=False, default=ChunkType.FIXED
    )
    section_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    parent_chunk_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("chunks.id", ondelete="SET NULL"),
        nullable=True,
    )
    embedding_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True
    )  # Qdrant point ID
    chunk_metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    document: Mapped["Document"] = relationship("Document", back_populates="chunks")
    parent_chunk: Mapped[Optional["Chunk"]] = relationship(
        "Chunk", remote_side=[id], backref="child_chunks"
    )

    def __repr__(self) -> str:
        return f"<Chunk {self.id[:8]} idx={self.chunk_index}>"
