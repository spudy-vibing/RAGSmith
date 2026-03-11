#!/usr/bin/env python3
"""
SEC Filing Ingestion Script

Processes downloaded SEC filings and ingests them into the database and vector store.

Usage:
    python scripts/ingest_filings.py
    python scripts/ingest_filings.py --source data/raw --tickers AAPL,MSFT
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.config import get_settings
from app.services.ingestion import IngestionPipeline
from app.models.document import FilingType

settings = get_settings()


async def main():
    parser = argparse.ArgumentParser(description="Ingest SEC filings")
    parser.add_argument(
        "--source",
        type=str,
        default="data/raw",
        help="Source directory with downloaded filings",
    )
    parser.add_argument(
        "--tickers",
        type=str,
        default=None,
        help="Comma-separated list of tickers to process",
    )
    parser.add_argument(
        "--types",
        type=str,
        default="10-K,10-Q",
        help="Filing types to process",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=512,
        help="Chunk size in tokens",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=50,
        help="Chunk overlap in tokens",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Documents per batch commit",
    )

    args = parser.parse_args()

    # Parse arguments
    tickers = None
    if args.tickers:
        tickers = [t.strip().upper() for t in args.tickers.split(",")]

    filing_types = []
    for t in args.types.split(","):
        t = t.strip()
        if t == "10-K":
            filing_types.append(FilingType.FORM_10K)
        elif t == "10-Q":
            filing_types.append(FilingType.FORM_10Q)
        elif t == "8-K":
            filing_types.append(FilingType.FORM_8K)

    print("SEC Filing Ingestion")
    print(f"  Source: {args.source}")
    print(f"  Tickers: {tickers or 'all'}")
    print(f"  Types: {[t.value for t in filing_types]}")
    print(f"  Chunk size: {args.chunk_size} tokens")
    print(f"  Chunk overlap: {args.chunk_overlap} tokens")
    print()

    # Create database engine and session
    engine = create_async_engine(settings.postgres_url, echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as session:
        # Create ingestion pipeline
        pipeline = IngestionPipeline(
            db=session,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
        )

        # Run ingestion
        results = await pipeline.ingest_directory(
            source_dir=args.source,
            tickers=tickers,
            filing_types=filing_types if filing_types else None,
            batch_size=args.batch_size,
        )

    await engine.dispose()

    # Print results
    print()
    print("Ingestion complete!")
    print(f"  Processed: {results['processed']}")
    print(f"  Skipped: {results['skipped']}")
    print(f"  Errors: {results['errors']}")
    print(f"  Chunks created: {results['chunks_created']}")

    if results["documents"]:
        print()
        print("Documents ingested:")
        for doc in results["documents"][:10]:
            print(f"  {doc['ticker']} {doc['form']} {doc['date']}: {doc['chunks']} chunks")
        if len(results["documents"]) > 10:
            print(f"  ... and {len(results['documents']) - 10} more")


if __name__ == "__main__":
    asyncio.run(main())
