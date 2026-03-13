#!/usr/bin/env python3
"""
Hierarchical Chunk Ingestion Script

Creates small child chunks (128 tokens) for retrieval and links them to
parent chunks (512 tokens) for context expansion. Children are stored in
Qdrant (ragsmith_hierarchical collection) + PostgreSQL. Parents are stored
in PostgreSQL only (no embedding needed — they're fetched by ID at runtime).

This is a one-time script required before using the parent_document strategy.

Usage:
    python scripts/ingest_hierarchical.py
    python scripts/ingest_hierarchical.py --tickers AAPL,MSFT
    python scripts/ingest_hierarchical.py --batch-size 20 --skip-existing
"""

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path
from uuid import uuid4

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.config import get_settings
from app.models.document import Chunk, ChunkType, Document
from app.services.chunking import ChunkingService
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStoreService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()


async def process_document(
    db: AsyncSession,
    doc_info: dict,
    chunker: ChunkingService,
    embedding_service: EmbeddingService,
    vector_store: VectorStoreService,
    embedding_model: str,
) -> dict:
    """Process a single document into hierarchical chunks."""
    text = doc_info["text"]
    if not text:
        return {"parents": 0, "children": 0, "skipped": True}

    # Generate hierarchical chunks
    small_chunks, parent_chunks = chunker.hierarchical_chunk(
        text,
        small_chunk_size=settings.child_chunk_size,
        parent_chunk_size=settings.parent_chunk_size,
    )

    if not parent_chunks:
        return {"parents": 0, "children": 0, "skipped": True}

    # Create parent chunk records in PG (no embedding)
    # Keep references so we can update child_count later (db.new won't work after flush)
    parent_ids = []
    parent_db_chunks = []
    for i, pc in enumerate(parent_chunks):
        parent_id = str(uuid4())
        parent_ids.append(parent_id)
        db_chunk = Chunk(
            id=parent_id,
            document_id=doc_info["id"],
            chunk_index=i,
            chunk_text=pc.text,
            chunk_tokens=pc.tokens,
            chunk_type=ChunkType.HIERARCHICAL,
            section_name=pc.section_name,
            embedding_id=None,  # Parents don't have embeddings
            chunk_metadata={"role": "parent", "child_count": 0},
        )
        db.add(db_chunk)
        parent_db_chunks.append(db_chunk)

    # Flush to get parent IDs committed
    await db.flush()

    # Create child chunk records + embed + upsert to Qdrant
    child_texts = []
    child_db_chunks = []

    for sc in small_chunks:
        child_id = str(uuid4())
        parent_idx = sc.metadata.get("parent_index", 0) if sc.metadata else 0
        parent_id = parent_ids[parent_idx] if parent_idx < len(parent_ids) else parent_ids[-1]

        db_chunk = Chunk(
            id=child_id,
            document_id=doc_info["id"],
            chunk_index=sc.index,
            chunk_text=sc.text,
            chunk_tokens=sc.tokens,
            chunk_type=ChunkType.HIERARCHICAL,
            section_name=sc.section_name,
            parent_chunk_id=parent_id,
            chunk_metadata={"role": "child", "parent_chunk_id": parent_id},
        )
        child_db_chunks.append(db_chunk)
        child_texts.append(sc.text)

    # Embed children
    embeddings = await embedding_service.embed_batch(child_texts, model=embedding_model)

    # Upsert to Qdrant
    child_ids = [c.id for c in child_db_chunks]
    metadatas = [
        {
            "document_id": doc_info["id"],
            "section": c.section_name,
            "parent_chunk_id": c.parent_chunk_id,
            "ticker": doc_info["ticker"],
            "filing_type": doc_info["filing_type"],
        }
        for c in child_db_chunks
    ]

    await vector_store.upsert(
        embeddings=embeddings,
        texts=child_texts,
        metadatas=metadatas,
        ids=child_ids,
    )

    # Set embedding_id on child chunks and add to session
    for chunk, eid in zip(child_db_chunks, child_ids):
        chunk.embedding_id = eid
        db.add(chunk)

    # Update parent child counts using kept references
    for i, parent_chunk in enumerate(parent_db_chunks):
        count = sum(
            1 for sc in small_chunks
            if (sc.metadata or {}).get("parent_index", 0) == i
        )
        parent_chunk.chunk_metadata = {"role": "parent", "child_count": count}

    await db.flush()

    return {"parents": len(parent_ids), "children": len(child_db_chunks), "skipped": False}


async def main():
    parser = argparse.ArgumentParser(description="Ingest hierarchical chunks for parent document RAG")
    parser.add_argument(
        "--tickers",
        type=str,
        default=None,
        help="Comma-separated list of tickers (default: all)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Number of documents to process per batch",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip documents that already have hierarchical chunks",
    )
    args = parser.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",")] if args.tickers else None

    # Set up database connection
    engine = create_async_engine(settings.postgres_url, echo=False)
    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    # Set up services
    embedding_service = EmbeddingService()
    vector_store = VectorStoreService(collection_name=settings.parent_doc_collection)
    chunker = ChunkingService(
        chunk_size=settings.parent_chunk_size,
        chunk_overlap=50,
    )
    embedding_model = settings.embedding_model

    # Ensure Qdrant collection exists
    logger.info(f"Ensuring collection '{settings.parent_doc_collection}' exists...")
    await vector_store.ensure_collection(
        dimension=embedding_service.get_embedding_dimension(embedding_model)
    )

    start_time = time.time()
    total_parents = 0
    total_children = 0
    total_docs = 0
    skipped_docs = 0

    async with session_maker() as db:
        # Query documents
        query = select(Document)
        if tickers:
            query = query.where(Document.ticker.in_(tickers))
        query = query.order_by(Document.ticker, Document.filing_date)

        result = await db.execute(query)
        documents = result.scalars().all()

        # Pre-extract document info to avoid lazy-loading issues after commit/rollback
        doc_infos = [
            {
                "id": doc.id,
                "ticker": doc.ticker,
                "filing_type": doc.filing_type.value,
                "filing_date": doc.filing_date,
                "text": doc.processed_text or doc.raw_text,
            }
            for doc in documents
        ]

        logger.info(f"Found {len(doc_infos)} documents to process")

        for i, doc_info in enumerate(doc_infos):
            # Skip if already has hierarchical chunks
            if args.skip_existing:
                existing = await db.execute(
                    select(func.count(Chunk.id)).where(
                        Chunk.document_id == doc_info["id"],
                        Chunk.chunk_type == ChunkType.HIERARCHICAL,
                    )
                )
                if existing.scalar() > 0:
                    logger.info(f"  Skipping {doc_info['ticker']} {doc_info['filing_type']} (already has hierarchical chunks)")
                    skipped_docs += 1
                    continue

            logger.info(f"[{i+1}/{len(doc_infos)}] Processing {doc_info['ticker']} {doc_info['filing_type']} {doc_info['filing_date']}...")

            try:
                stats = await process_document(
                    db, doc_info, chunker, embedding_service, vector_store, embedding_model
                )

                if stats["skipped"]:
                    logger.warning(f"  Skipped (no text)")
                    skipped_docs += 1
                    continue

                total_parents += stats["parents"]
                total_children += stats["children"]
                total_docs += 1

                logger.info(f"  Created {stats['parents']} parents, {stats['children']} children")

                # Commit per document to avoid losing progress
                await db.commit()

            except Exception as e:
                logger.error(f"  Error processing {doc_info['ticker']}: {e}")
                await db.rollback()

    elapsed = time.time() - start_time
    logger.info(f"\nDone! Processed {total_docs} documents in {elapsed:.1f}s")
    logger.info(f"  Parents: {total_parents}")
    logger.info(f"  Children: {total_children}")
    logger.info(f"  Skipped: {skipped_docs}")
    logger.info(f"  Collection: {settings.parent_doc_collection}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
