"""Chunking service for document processing."""

import re
from dataclasses import dataclass
from typing import Optional

import tiktoken

from app.config import get_settings
from app.models.document import ChunkType

settings = get_settings()


@dataclass
class ChunkResult:
    """Result from chunking operation."""

    text: str
    tokens: int
    index: int
    chunk_type: ChunkType
    section_name: Optional[str] = None
    metadata: Optional[dict] = None


class ChunkingService:
    """Service for chunking documents into smaller pieces."""

    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        encoding_name: str = "cl100k_base",
    ):
        self.chunk_size = chunk_size or settings.default_chunk_size
        self.chunk_overlap = chunk_overlap or settings.default_chunk_overlap
        self.encoding = tiktoken.get_encoding(encoding_name)

    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        return len(self.encoding.encode(text))

    def fixed_size_chunk(
        self,
        text: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> list[ChunkResult]:
        """
        Split text into fixed-size chunks based on token count.

        Args:
            text: Text to chunk
            chunk_size: Target chunk size in tokens
            chunk_overlap: Overlap between chunks in tokens

        Returns:
            List of ChunkResult objects
        """
        chunk_size = chunk_size or self.chunk_size
        chunk_overlap = chunk_overlap or self.chunk_overlap

        # Encode full text to tokens
        tokens = self.encoding.encode(text)

        if len(tokens) <= chunk_size:
            return [
                ChunkResult(
                    text=text,
                    tokens=len(tokens),
                    index=0,
                    chunk_type=ChunkType.FIXED,
                )
            ]

        chunks = []
        start = 0
        index = 0

        while start < len(tokens):
            # Get chunk tokens
            end = min(start + chunk_size, len(tokens))
            chunk_tokens = tokens[start:end]

            # Decode back to text
            chunk_text = self.encoding.decode(chunk_tokens)

            chunks.append(
                ChunkResult(
                    text=chunk_text,
                    tokens=len(chunk_tokens),
                    index=index,
                    chunk_type=ChunkType.FIXED,
                )
            )

            # Move start position (with overlap)
            start = end - chunk_overlap if end < len(tokens) else end
            index += 1

        return chunks

    def sentence_aware_chunk(
        self,
        text: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> list[ChunkResult]:
        """
        Split text into chunks respecting sentence boundaries.

        Args:
            text: Text to chunk
            chunk_size: Target chunk size in tokens
            chunk_overlap: Overlap between chunks in tokens

        Returns:
            List of ChunkResult objects
        """
        chunk_size = chunk_size or self.chunk_size
        chunk_overlap = chunk_overlap or self.chunk_overlap

        # Split into sentences
        sentence_pattern = r'(?<=[.!?])\s+(?=[A-Z])'
        sentences = re.split(sentence_pattern, text)

        chunks = []
        current_chunk = []
        current_tokens = 0
        index = 0

        for sentence in sentences:
            sentence_tokens = self.count_tokens(sentence)

            # If single sentence exceeds chunk size, use fixed chunking for it
            if sentence_tokens > chunk_size:
                # First, save current chunk if exists
                if current_chunk:
                    chunk_text = " ".join(current_chunk)
                    chunks.append(
                        ChunkResult(
                            text=chunk_text,
                            tokens=current_tokens,
                            index=index,
                            chunk_type=ChunkType.FIXED,
                        )
                    )
                    index += 1
                    current_chunk = []
                    current_tokens = 0

                # Chunk the long sentence
                sub_chunks = self.fixed_size_chunk(sentence, chunk_size, chunk_overlap)
                for sub_chunk in sub_chunks:
                    sub_chunk.index = index
                    chunks.append(sub_chunk)
                    index += 1
                continue

            # Check if adding sentence exceeds chunk size
            if current_tokens + sentence_tokens > chunk_size and current_chunk:
                # Save current chunk
                chunk_text = " ".join(current_chunk)
                chunks.append(
                    ChunkResult(
                        text=chunk_text,
                        tokens=current_tokens,
                        index=index,
                        chunk_type=ChunkType.FIXED,
                    )
                )
                index += 1

                # Start new chunk with overlap
                # Keep last few sentences for overlap
                overlap_tokens = 0
                overlap_sentences = []
                for s in reversed(current_chunk):
                    s_tokens = self.count_tokens(s)
                    if overlap_tokens + s_tokens <= chunk_overlap:
                        overlap_sentences.insert(0, s)
                        overlap_tokens += s_tokens
                    else:
                        break

                current_chunk = overlap_sentences
                current_tokens = overlap_tokens

            current_chunk.append(sentence)
            current_tokens += sentence_tokens

        # Don't forget the last chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append(
                ChunkResult(
                    text=chunk_text,
                    tokens=current_tokens,
                    index=index,
                    chunk_type=ChunkType.FIXED,
                )
            )

        return chunks

    def section_based_chunk(
        self,
        text: str,
        sections: dict[str, str],
        chunk_size: Optional[int] = None,
    ) -> list[ChunkResult]:
        """
        Chunk text by SEC filing sections, then apply fixed chunking within sections.

        Args:
            text: Full document text
            sections: Dict of section_name -> section_text
            chunk_size: Target chunk size in tokens

        Returns:
            List of ChunkResult objects with section metadata
        """
        chunk_size = chunk_size or self.chunk_size

        all_chunks = []
        index = 0

        for section_name, section_text in sections.items():
            if not section_text.strip():
                continue

            # Chunk this section
            section_chunks = self.sentence_aware_chunk(
                section_text,
                chunk_size=chunk_size,
            )

            for chunk in section_chunks:
                chunk.index = index
                chunk.section_name = section_name
                chunk.chunk_type = ChunkType.SECTION
                all_chunks.append(chunk)
                index += 1

        return all_chunks

    def hierarchical_chunk(
        self,
        text: str,
        small_chunk_size: int = 200,
        parent_chunk_size: int = 512,
    ) -> tuple[list[ChunkResult], list[ChunkResult]]:
        """
        Create hierarchical chunks (small for retrieval, large for context).

        Uses sentence-aware splitting for both parent and child chunks so
        boundaries align with sentence endings. Children are created from
        each parent's text, preserving the parent-child mapping.

        Args:
            text: Text to chunk
            small_chunk_size: Size of small/child chunks in tokens (default 200)
            parent_chunk_size: Size of parent chunks in tokens (default 512)

        Returns:
            Tuple of (small_chunks, parent_chunks)
        """
        # Create parent chunks with meaningful overlap so topics aren't
        # split right at a boundary
        parent_chunks = self.sentence_aware_chunk(
            text,
            chunk_size=parent_chunk_size,
            chunk_overlap=100,
        )

        for chunk in parent_chunks:
            chunk.chunk_type = ChunkType.HIERARCHICAL

        # Create child chunks from each parent using sentence-aware splitting
        # so children are coherent sentences, not mid-sentence cuts
        small_chunks = []
        small_index = 0

        for parent_idx, parent in enumerate(parent_chunks):
            child_chunks = self.sentence_aware_chunk(
                parent.text,
                chunk_size=small_chunk_size,
                chunk_overlap=30,
            )

            for child in child_chunks:
                child.index = small_index
                child.chunk_type = ChunkType.HIERARCHICAL
                child.metadata = {"parent_index": parent_idx}
                small_chunks.append(child)
                small_index += 1

        return small_chunks, parent_chunks
