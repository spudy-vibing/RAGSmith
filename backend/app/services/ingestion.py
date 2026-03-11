"""Document ingestion pipeline."""

import json
from datetime import date, datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.document import Chunk, ChunkType, Document, FilingType
from app.services.chunking import ChunkingService
from app.services.embedding import EmbeddingService
from app.services.sec_parser import SECFilingParser
from app.services.vector_store import VectorStoreService

settings = get_settings()


class IngestionPipeline:
    """Pipeline for ingesting SEC filings into the database and vector store."""

    def __init__(
        self,
        db: AsyncSession,
        chunk_size: int = None,
        chunk_overlap: int = None,
        embedding_model: str = None,
    ):
        self.db = db
        self.parser = SECFilingParser()
        self.chunker = ChunkingService(
            chunk_size=chunk_size or settings.default_chunk_size,
            chunk_overlap=chunk_overlap or settings.default_chunk_overlap,
        )
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.embedding_model = embedding_model or settings.embedding_model

    async def ingest_directory(
        self,
        source_dir: str,
        tickers: Optional[list[str]] = None,
        filing_types: Optional[list[FilingType]] = None,
        batch_size: int = 10,
    ) -> dict:
        """
        Ingest all filings from a directory.

        Args:
            source_dir: Directory containing downloaded filings
            tickers: Filter by tickers (None = all)
            filing_types: Filter by filing types (None = all)
            batch_size: Number of documents to process before committing

        Returns:
            Summary of ingestion results
        """
        source_path = Path(source_dir)
        results = {
            "processed": 0,
            "skipped": 0,
            "errors": 0,
            "chunks_created": 0,
            "documents": [],
        }

        # Ensure vector store collection exists
        dimension = self.embedding_service.get_embedding_dimension(self.embedding_model)
        await self.vector_store.ensure_collection(dimension)

        # Find all filing directories
        filing_dirs = []
        for ticker_dir in source_path.iterdir():
            if not ticker_dir.is_dir():
                continue

            ticker = ticker_dir.name.upper()
            if tickers and ticker not in tickers:
                continue

            for filing_dir in ticker_dir.iterdir():
                if not filing_dir.is_dir():
                    continue

                metadata_file = filing_dir / "metadata.json"
                if metadata_file.exists():
                    filing_dirs.append((ticker, filing_dir, metadata_file))

        print(f"Found {len(filing_dirs)} filings to process")

        # Process filings
        for i, (ticker, filing_dir, metadata_file) in enumerate(filing_dirs):
            try:
                # Load metadata
                metadata = json.loads(metadata_file.read_text())

                # Filter by filing type
                form_type = metadata.get("form", "")
                if filing_types:
                    if not any(ft.value == form_type for ft in filing_types):
                        results["skipped"] += 1
                        continue

                # Find the main filing document
                doc_files = list(filing_dir.glob("*.htm")) + list(filing_dir.glob("*.html"))
                if not doc_files:
                    doc_files = list(filing_dir.glob("*.txt"))

                if not doc_files:
                    print(f"  No document found in {filing_dir}")
                    results["errors"] += 1
                    continue

                # Use the primary document or first available
                primary_doc = metadata.get("primary_document", "")
                doc_file = None
                for df in doc_files:
                    if df.name == primary_doc:
                        doc_file = df
                        break
                if not doc_file:
                    doc_file = doc_files[0]

                # Ingest the document
                doc, chunk_count = await self.ingest_document(
                    file_path=doc_file,
                    ticker=ticker,
                    metadata=metadata,
                )

                results["processed"] += 1
                results["chunks_created"] += chunk_count
                results["documents"].append({
                    "id": doc.id,
                    "ticker": ticker,
                    "form": form_type,
                    "date": metadata.get("filing_date"),
                    "chunks": chunk_count,
                })

                # Commit in batches
                if (i + 1) % batch_size == 0:
                    await self.db.commit()
                    print(f"  Committed batch {(i + 1) // batch_size}")

            except Exception as e:
                print(f"  Error processing {filing_dir}: {e}")
                await self.db.rollback()  # Rollback on error
                results["errors"] += 1
                continue

        # Final commit
        await self.db.commit()

        return results

    async def ingest_document(
        self,
        file_path: Path,
        ticker: str,
        metadata: dict,
    ) -> tuple[Document, int]:
        """
        Ingest a single document.

        Args:
            file_path: Path to the filing document
            ticker: Company ticker
            metadata: Filing metadata

        Returns:
            Tuple of (Document, chunk_count)
        """
        # Read and parse document
        content = file_path.read_text(encoding="utf-8", errors="ignore")

        if file_path.suffix.lower() in [".htm", ".html"]:
            parsed = self.parser.parse_html(content)
        else:
            parsed = self.parser.parse_text(content)

        # Map filing type
        form_type = metadata.get("form", "10-K")
        filing_type = FilingType.FORM_10K
        if form_type == "10-Q":
            filing_type = FilingType.FORM_10Q
        elif form_type == "8-K":
            filing_type = FilingType.FORM_8K

        # Parse filing date
        filing_date_str = metadata.get("filing_date", "")
        try:
            filing_date = datetime.strptime(filing_date_str, "%Y-%m-%d").date()
        except ValueError:
            filing_date = date.today()

        # Create document record
        document = Document(
            id=str(uuid4()),
            company_name=metadata.get("company_name", ticker),
            ticker=ticker,
            cik=metadata.get("cik", "").zfill(10),
            filing_type=filing_type,
            filing_date=filing_date,
            accession_number=metadata.get("accession_number", ""),
            url=metadata.get("url"),
            raw_text=parsed.raw_text[:100000],  # Truncate for storage
            processed_text=parsed.clean_text[:100000],
            sections=parsed.sections,
            doc_metadata=parsed.metadata,
            file_size=file_path.stat().st_size,
        )

        self.db.add(document)
        await self.db.flush()  # Get the document ID

        # Create chunks
        chunks = self._create_chunks(document.id, parsed)

        # Generate embeddings in batches
        chunk_texts = [c.chunk_text for c in chunks]
        embeddings = await self.embedding_service.embed_batch(
            chunk_texts,
            model=self.embedding_model,
            batch_size=100,
        )

        # Prepare data for vector store
        metadatas = [
            {
                "document_id": document.id,
                "ticker": ticker,
                "filing_type": filing_type.value,
                "filing_date": filing_date.isoformat(),
                "section": c.section_name,
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ]

        # Insert into vector store
        point_ids = await self.vector_store.upsert(
            embeddings=embeddings,
            texts=chunk_texts,
            metadatas=metadatas,
        )

        # Update chunk records with embedding IDs
        for chunk, point_id in zip(chunks, point_ids):
            chunk.embedding_id = point_id

        # Add chunks to session
        for chunk in chunks:
            self.db.add(chunk)

        return document, len(chunks)

    def _create_chunks(self, document_id: str, parsed) -> list[Chunk]:
        """Create chunk records from parsed document."""
        chunks = []

        # Get key sections for more focused chunking
        key_sections = self.parser.get_key_sections(parsed.sections)

        if key_sections:
            # Chunk by sections
            chunk_results = self.chunker.section_based_chunk(
                parsed.clean_text,
                key_sections,
            )
        else:
            # Fall back to sentence-aware chunking
            chunk_results = self.chunker.sentence_aware_chunk(parsed.clean_text)

        for result in chunk_results:
            chunk = Chunk(
                id=str(uuid4()),
                document_id=document_id,
                chunk_index=result.index,
                chunk_text=result.text,
                chunk_tokens=result.tokens,
                chunk_type=result.chunk_type,
                section_name=result.section_name,
                chunk_metadata=result.metadata,
            )
            chunks.append(chunk)

        return chunks
