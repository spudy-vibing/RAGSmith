#!/usr/bin/env python3
"""
SEC EDGAR Filing Downloader

Downloads 10-K and 10-Q filings for specified companies from SEC EDGAR.
Respects rate limits (10 requests/second) and stores raw HTML files.

Usage:
    python scripts/download_sec_filings.py
    python scripts/download_sec_filings.py --tickers AAPL,MSFT --years 2023,2024
"""

import argparse
import asyncio
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from tqdm import tqdm

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import get_settings

settings = get_settings()

# Top 20 S&P 500 companies
DEFAULT_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA",  # Tech
    "JPM", "BRK-B", "V", "MA",  # Finance
    "UNH", "JNJ", "PFE",  # Healthcare
    "WMT", "PG", "KO",  # Consumer
    "XOM", "CVX", "TSLA", "HD",  # Industrial
]

DEFAULT_YEARS = [2023, 2024, 2025]
FILING_TYPES = ["10-K", "10-Q"]

# SEC EDGAR API endpoints
SEC_COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_FILING_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{filename}"

# Rate limiting: 10 requests per second
RATE_LIMIT_DELAY = 0.1  # 100ms between requests


class SECDownloader:
    """Downloads SEC filings from EDGAR."""

    def __init__(self, output_dir: str = "data/raw"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.headers = {
            "User-Agent": settings.sec_user_agent,
            "Accept-Encoding": "gzip, deflate",
        }

        self.ticker_to_cik: dict[str, str] = {}
        self.cik_to_company: dict[str, dict] = {}

    async def load_company_tickers(self, client: httpx.AsyncClient) -> None:
        """Load mapping of tickers to CIKs from SEC."""
        print("Loading company ticker mappings...")

        response = await client.get(SEC_COMPANY_TICKERS_URL)
        response.raise_for_status()

        data = response.json()

        for entry in data.values():
            ticker = entry["ticker"]
            cik = str(entry["cik_str"]).zfill(10)
            self.ticker_to_cik[ticker] = cik
            self.cik_to_company[cik] = {
                "ticker": ticker,
                "name": entry["title"],
            }

        print(f"Loaded {len(self.ticker_to_cik)} company mappings")

    async def get_company_filings(
        self,
        client: httpx.AsyncClient,
        cik: str,
        filing_types: list[str],
        years: list[int],
    ) -> list[dict]:
        """Get list of filings for a company."""
        url = SEC_SUBMISSIONS_URL.format(cik=cik)

        await asyncio.sleep(RATE_LIMIT_DELAY)
        response = await client.get(url)
        response.raise_for_status()

        data = response.json()

        filings = []
        recent = data.get("filings", {}).get("recent", {})

        if not recent:
            return filings

        # Combine filing data
        for i in range(len(recent.get("accessionNumber", []))):
            form = recent["form"][i]
            filing_date = recent["filingDate"][i]
            accession = recent["accessionNumber"][i]
            primary_doc = recent["primaryDocument"][i]

            # Filter by form type and year
            if form not in filing_types:
                continue

            filing_year = int(filing_date[:4])
            if filing_year not in years:
                continue

            filings.append({
                "form": form,
                "filing_date": filing_date,
                "accession_number": accession,
                "primary_document": primary_doc,
                "cik": cik,
            })

        return filings

    async def download_filing(
        self,
        client: httpx.AsyncClient,
        filing: dict,
        ticker: str,
    ) -> Optional[Path]:
        """Download a single filing."""
        cik = filing["cik"].lstrip("0")
        accession = filing["accession_number"].replace("-", "")
        filename = filing["primary_document"]

        url = SEC_FILING_URL.format(
            cik=cik,
            accession=accession,
            filename=filename,
        )

        # Create output path
        output_path = self.output_dir / ticker / filing["accession_number"]
        output_path.mkdir(parents=True, exist_ok=True)

        file_path = output_path / filename
        metadata_path = output_path / "metadata.json"

        # Skip if already downloaded
        if file_path.exists() and metadata_path.exists():
            return file_path

        try:
            await asyncio.sleep(RATE_LIMIT_DELAY)
            response = await client.get(url)
            response.raise_for_status()

            # Save filing content
            file_path.write_bytes(response.content)

            # Save metadata
            metadata = {
                **filing,
                "ticker": ticker,
                "company_name": self.cik_to_company.get(filing["cik"], {}).get("name"),
                "url": url,
                "downloaded_at": datetime.utcnow().isoformat(),
                "file_size": len(response.content),
            }
            metadata_path.write_text(json.dumps(metadata, indent=2))

            return file_path

        except httpx.HTTPStatusError as e:
            print(f"  Error downloading {url}: {e}")
            return None

    async def download_all(
        self,
        tickers: list[str],
        years: list[int],
        filing_types: list[str],
    ) -> dict:
        """Download all filings for specified tickers and years."""
        results = {
            "downloaded": 0,
            "skipped": 0,
            "errors": 0,
            "filings": [],
        }

        async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
            # Load ticker mappings
            await self.load_company_tickers(client)

            # Process each ticker
            for ticker in tqdm(tickers, desc="Companies"):
                # Handle tickers with special characters
                lookup_ticker = ticker.replace("-", ".")

                cik = self.ticker_to_cik.get(ticker) or self.ticker_to_cik.get(lookup_ticker)
                if not cik:
                    print(f"  Warning: CIK not found for {ticker}")
                    continue

                # Get filing list
                try:
                    filings = await self.get_company_filings(
                        client, cik, filing_types, years
                    )
                except Exception as e:
                    print(f"  Error getting filings for {ticker}: {e}")
                    results["errors"] += 1
                    continue

                print(f"  {ticker}: Found {len(filings)} filings")

                # Download each filing
                for filing in filings:
                    result = await self.download_filing(client, filing, ticker)

                    if result:
                        if result.stat().st_size > 0:
                            results["downloaded"] += 1
                        else:
                            results["skipped"] += 1
                        results["filings"].append({
                            "ticker": ticker,
                            "form": filing["form"],
                            "date": filing["filing_date"],
                            "path": str(result),
                        })
                    else:
                        results["errors"] += 1

        return results


async def main():
    parser = argparse.ArgumentParser(description="Download SEC EDGAR filings")
    parser.add_argument(
        "--tickers",
        type=str,
        default=",".join(DEFAULT_TICKERS),
        help="Comma-separated list of tickers",
    )
    parser.add_argument(
        "--years",
        type=str,
        default=",".join(map(str, DEFAULT_YEARS)),
        help="Comma-separated list of years",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/raw",
        help="Output directory",
    )
    parser.add_argument(
        "--types",
        type=str,
        default=",".join(FILING_TYPES),
        help="Filing types (10-K,10-Q,8-K)",
    )

    args = parser.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",")]
    years = [int(y.strip()) for y in args.years.split(",")]
    filing_types = [t.strip() for t in args.types.split(",")]

    print(f"Downloading SEC filings...")
    print(f"  Tickers: {len(tickers)} companies")
    print(f"  Years: {years}")
    print(f"  Types: {filing_types}")
    print(f"  Output: {args.output}")
    print()

    downloader = SECDownloader(output_dir=args.output)
    results = await downloader.download_all(tickers, years, filing_types)

    print()
    print("Download complete!")
    print(f"  Downloaded: {results['downloaded']}")
    print(f"  Skipped (already exists): {results['skipped']}")
    print(f"  Errors: {results['errors']}")

    # Save summary
    summary_path = Path(args.output) / "download_summary.json"
    summary_path.write_text(json.dumps(results, indent=2))
    print(f"  Summary saved to: {summary_path}")


if __name__ == "__main__":
    asyncio.run(main())
