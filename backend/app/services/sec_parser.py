"""SEC filing parser for extracting text and sections."""

import re
from dataclasses import dataclass
from typing import Optional

from bs4 import BeautifulSoup


@dataclass
class ParsedFiling:
    """Parsed SEC filing data."""

    raw_text: str
    clean_text: str
    sections: dict[str, str]
    metadata: dict


# SEC 10-K/10-Q section patterns
SECTION_PATTERNS = {
    "item_1": r"item\s*1[.\s]*business",
    "item_1a": r"item\s*1a[.\s]*risk\s*factors",
    "item_1b": r"item\s*1b[.\s]*unresolved\s*staff\s*comments",
    "item_2": r"item\s*2[.\s]*properties",
    "item_3": r"item\s*3[.\s]*legal\s*proceedings",
    "item_4": r"item\s*4[.\s]*mine\s*safety",
    "item_5": r"item\s*5[.\s]*market",
    "item_6": r"item\s*6[.\s]*(?:reserved|selected)",
    "item_7": r"item\s*7[.\s]*management.?s?\s*discussion",
    "item_7a": r"item\s*7a[.\s]*quantitative",
    "item_8": r"item\s*8[.\s]*financial\s*statements",
    "item_9": r"item\s*9[.\s]*changes\s*in",
    "item_9a": r"item\s*9a[.\s]*controls",
    "item_9b": r"item\s*9b[.\s]*other\s*information",
    "item_10": r"item\s*10[.\s]*directors",
    "item_11": r"item\s*11[.\s]*executive\s*compensation",
    "item_12": r"item\s*12[.\s]*security\s*ownership",
    "item_13": r"item\s*13[.\s]*certain\s*relationships",
    "item_14": r"item\s*14[.\s]*principal\s*account",
    "item_15": r"item\s*15[.\s]*exhibits",
}


class SECFilingParser:
    """Parser for SEC filing documents."""

    def __init__(self):
        self.section_patterns = {
            name: re.compile(pattern, re.IGNORECASE)
            for name, pattern in SECTION_PATTERNS.items()
        }

    def parse_html(self, html_content: str) -> ParsedFiling:
        """
        Parse SEC filing HTML content.

        Args:
            html_content: Raw HTML content of the filing

        Returns:
            ParsedFiling with extracted text and sections
        """
        # Parse HTML
        soup = BeautifulSoup(html_content, "lxml")

        # Remove script and style elements
        for element in soup(["script", "style", "meta", "link"]):
            element.decompose()

        # Extract raw text
        raw_text = soup.get_text(separator="\n")

        # Clean text
        clean_text = self._clean_text(raw_text)

        # Extract sections
        sections = self._extract_sections(clean_text)

        # Extract metadata from document
        metadata = self._extract_metadata(soup, clean_text)

        return ParsedFiling(
            raw_text=raw_text,
            clean_text=clean_text,
            sections=sections,
            metadata=metadata,
        )

    def parse_text(self, text_content: str) -> ParsedFiling:
        """
        Parse plain text SEC filing.

        Args:
            text_content: Plain text content

        Returns:
            ParsedFiling with extracted sections
        """
        clean_text = self._clean_text(text_content)
        sections = self._extract_sections(clean_text)

        return ParsedFiling(
            raw_text=text_content,
            clean_text=clean_text,
            sections=sections,
            metadata={},
        )

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Replace multiple whitespace with single space
        text = re.sub(r"[ \t]+", " ", text)

        # Replace multiple newlines with double newline
        text = re.sub(r"\n\s*\n", "\n\n", text)

        # Remove page numbers and headers/footers patterns
        text = re.sub(r"\n\s*\d+\s*\n", "\n", text)
        text = re.sub(r"table of contents", "", text, flags=re.IGNORECASE)

        # Remove excessive whitespace
        lines = [line.strip() for line in text.split("\n")]
        text = "\n".join(line for line in lines if line)

        return text.strip()

    def _extract_sections(self, text: str) -> dict[str, str]:
        """Extract sections from filing text."""
        sections = {}

        # Find all section positions
        section_positions = []
        for name, pattern in self.section_patterns.items():
            matches = list(pattern.finditer(text))
            for match in matches:
                section_positions.append((match.start(), name, match.group()))

        # Sort by position
        section_positions.sort(key=lambda x: x[0])

        # Extract text between sections
        for i, (start_pos, name, _) in enumerate(section_positions):
            # Find end position (start of next section or end of text)
            if i + 1 < len(section_positions):
                end_pos = section_positions[i + 1][0]
            else:
                end_pos = len(text)

            section_text = text[start_pos:end_pos].strip()

            # Only keep if there's meaningful content
            if len(section_text) > 100:
                # Remove section header from content
                # Note: pattern is already compiled with IGNORECASE flag
                section_text = self.section_patterns[name].sub(
                    "",
                    section_text,
                    count=1,
                ).strip()

                sections[name] = section_text

        return sections

    def _extract_metadata(self, soup: BeautifulSoup, text: str) -> dict:
        """Extract metadata from filing."""
        metadata = {}

        # Try to find fiscal year end
        fiscal_pattern = r"fiscal\s*year\s*end(?:ed|ing)?\s*(?:on\s*)?(\w+\s*\d+,?\s*\d{4})"
        match = re.search(fiscal_pattern, text, re.IGNORECASE)
        if match:
            metadata["fiscal_year_end"] = match.group(1)

        # Try to find filing date
        filing_pattern = r"(?:filed|date)\s*(?:of\s*report)?:?\s*(\w+\s*\d+,?\s*\d{4})"
        match = re.search(filing_pattern, text, re.IGNORECASE)
        if match:
            metadata["report_date"] = match.group(1)

        return metadata

    def get_key_sections(
        self,
        sections: dict[str, str],
        include: Optional[list[str]] = None,
    ) -> dict[str, str]:
        """
        Get key sections for RAG.

        Default key sections:
        - Item 1: Business
        - Item 1A: Risk Factors
        - Item 7: MD&A
        - Item 8: Financial Statements
        """
        if include is None:
            include = ["item_1", "item_1a", "item_7", "item_7a", "item_8"]

        return {k: v for k, v in sections.items() if k in include}
