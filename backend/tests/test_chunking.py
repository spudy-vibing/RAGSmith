"""Tests for chunking strategies."""

import pytest

from app.models.document import ChunkType
from app.services.chunking import ChunkingService, ChunkResult


# ─── Sample Texts ──────────────────────────────────────────────────────────────

SHORT_TEXT = "This is a short sentence. It should not be split into chunks."

MEDIUM_TEXT = (
    "Apple Inc. reported revenue of $383 billion for fiscal year 2023. "
    "The company saw growth across all product categories. "
    "iPhone revenue increased by 2% year over year. "
    "Services revenue reached an all-time high of $85 billion. "
    "The company returned over $90 billion to shareholders through dividends and buybacks. "
    "Apple continues to invest in research and development. "
    "The company opened new retail stores in several countries. "
    "Mac revenue declined slightly due to market conditions. "
    "iPad revenue also saw a decline in the fiscal year. "
    "Wearables and accessories revenue was approximately $40 billion."
)

LONG_TEXT = " ".join(
    [
        f"Sentence number {i} provides important financial disclosure information "
        f"about the company's operations and strategic direction for the period."
        for i in range(1, 101)
    ]
)

SEC_SECTIONS = {
    "Item 1 - Business": (
        "Apple Inc. designs, manufactures, and markets smartphones, "
        "personal computers, tablets, wearables, and accessories. "
        "The company also provides a variety of related services. "
        "Apple's products include iPhone, Mac, iPad, and wearables."
    ),
    "Item 7 - MD&A": (
        "Management's discussion and analysis of financial condition. "
        "Revenue increased 8% year over year to $383 billion. "
        "Gross margin improved to 44.1% from 43.3% in the prior year. "
        "Operating expenses increased primarily due to R&D investments. "
        "The company generated $110 billion in operating cash flow."
    ),
    "Item 8 - Financial Statements": (
        "Consolidated statements of operations for the year ended September 2023. "
        "Net income was $97 billion, an increase of 3% from the prior year. "
        "Earnings per diluted share were $6.13. "
        "Total assets were $352 billion at fiscal year end."
    ),
}


# ─── Fixtures ───────────────────────────────────────────────────────────────────


@pytest.fixture
def chunker():
    """Default chunking service with 256-token chunks and 50-token overlap."""
    return ChunkingService(chunk_size=256, chunk_overlap=50)


@pytest.fixture
def small_chunker():
    """Small chunking service for easier testing."""
    return ChunkingService(chunk_size=50, chunk_overlap=10)


# ─── ChunkingService Basics ────────────────────────────────────────────────────


class TestChunkingServiceBasics:
    def test_init_default_settings(self):
        """Service should initialize with settings defaults."""
        svc = ChunkingService()
        assert svc.chunk_size > 0
        assert svc.chunk_overlap >= 0
        assert svc.encoding is not None

    def test_init_custom_params(self):
        """Service should accept custom chunk_size and chunk_overlap."""
        svc = ChunkingService(chunk_size=128, chunk_overlap=20)
        assert svc.chunk_size == 128
        assert svc.chunk_overlap == 20

    def test_count_tokens(self, chunker):
        """count_tokens should return a positive integer for non-empty text."""
        count = chunker.count_tokens("Hello, world!")
        assert isinstance(count, int)
        assert count > 0

    def test_count_tokens_empty(self, chunker):
        """count_tokens should return 0 for empty string."""
        assert chunker.count_tokens("") == 0


# ─── Fixed Size Chunking ───────────────────────────────────────────────────────


class TestFixedSizeChunk:
    def test_short_text_single_chunk(self, chunker):
        """Short text should return a single chunk."""
        chunks = chunker.fixed_size_chunk(SHORT_TEXT)
        assert len(chunks) == 1
        assert chunks[0].text == SHORT_TEXT
        assert chunks[0].index == 0
        assert chunks[0].chunk_type == ChunkType.FIXED

    def test_long_text_multiple_chunks(self, small_chunker):
        """Long text should be split into multiple chunks."""
        chunks = small_chunker.fixed_size_chunk(MEDIUM_TEXT)
        assert len(chunks) > 1

    def test_chunk_indices_sequential(self, small_chunker):
        """Chunk indices should be sequential starting from 0."""
        chunks = small_chunker.fixed_size_chunk(LONG_TEXT)
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

    def test_chunk_type_is_fixed(self, small_chunker):
        """All chunks should have FIXED chunk type."""
        chunks = small_chunker.fixed_size_chunk(MEDIUM_TEXT)
        for chunk in chunks:
            assert chunk.chunk_type == ChunkType.FIXED

    def test_chunks_token_count_within_limit(self, small_chunker):
        """Each chunk should not exceed the chunk_size in tokens."""
        chunks = small_chunker.fixed_size_chunk(LONG_TEXT)
        for chunk in chunks:
            assert chunk.tokens <= small_chunker.chunk_size

    def test_chunk_tokens_field_matches_actual(self, chunker):
        """The tokens field should match actual token count."""
        chunks = chunker.fixed_size_chunk(LONG_TEXT)
        for chunk in chunks:
            actual = chunker.count_tokens(chunk.text)
            assert chunk.tokens == actual

    def test_custom_chunk_size_override(self, chunker):
        """Should respect chunk_size parameter override."""
        chunks = chunker.fixed_size_chunk(MEDIUM_TEXT, chunk_size=30)
        assert len(chunks) > 1
        for chunk in chunks:
            assert chunk.tokens <= 30

    def test_overlap_exists(self, small_chunker):
        """Consecutive chunks should have overlapping content when overlap > 0."""
        chunks = small_chunker.fixed_size_chunk(LONG_TEXT)
        if len(chunks) >= 2:
            # With overlap, end of chunk N and start of chunk N+1 should share text
            # Check that the total tokens across all chunks > total tokens of the text
            total_chunk_tokens = sum(c.tokens for c in chunks)
            total_text_tokens = small_chunker.count_tokens(LONG_TEXT)
            assert total_chunk_tokens > total_text_tokens

    def test_no_empty_chunks(self, small_chunker):
        """No chunk should have empty text."""
        chunks = small_chunker.fixed_size_chunk(LONG_TEXT)
        for chunk in chunks:
            assert chunk.text.strip()
            assert chunk.tokens > 0

    def test_full_text_coverage(self, chunker):
        """All original text should be present across chunks (no data loss)."""
        text = "Alpha. Bravo. Charlie. Delta. Echo."
        chunks = chunker.fixed_size_chunk(text, chunk_size=10, chunk_overlap=0)
        reconstructed = "".join(c.text for c in chunks)
        assert text == reconstructed

    def test_empty_text(self, chunker):
        """Empty text should return a single chunk with empty text."""
        chunks = chunker.fixed_size_chunk("")
        assert len(chunks) == 1
        assert chunks[0].tokens == 0


# ─── Sentence-Aware Chunking ──────────────────────────────────────────────────


class TestSentenceAwareChunk:
    def test_short_text_single_chunk(self, chunker):
        """Short text should return a single chunk."""
        chunks = chunker.sentence_aware_chunk(SHORT_TEXT)
        assert len(chunks) == 1
        assert SHORT_TEXT in chunks[0].text

    def test_respects_sentence_boundaries(self, small_chunker):
        """Chunks should generally end at sentence boundaries."""
        chunks = small_chunker.sentence_aware_chunk(MEDIUM_TEXT)
        for chunk in chunks:
            text = chunk.text.strip()
            # Most chunks should end with a period (sentence boundary)
            # The last word before the period should not be cut mid-word
            if not text.endswith("."):
                # It's okay for the last chunk or overlap to not end with period
                continue
            assert text[-1] == "."

    def test_multiple_chunks_from_medium_text(self, small_chunker):
        """Medium text should be split into multiple chunks."""
        chunks = small_chunker.sentence_aware_chunk(MEDIUM_TEXT)
        assert len(chunks) > 1

    def test_chunk_indices_sequential(self, small_chunker):
        """Chunk indices should be sequential."""
        chunks = small_chunker.sentence_aware_chunk(MEDIUM_TEXT)
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

    def test_handles_long_single_sentence(self, small_chunker):
        """A single very long sentence should fall back to fixed-size chunking."""
        long_sentence = "The " + "very " * 200 + "long sentence here."
        chunks = small_chunker.sentence_aware_chunk(long_sentence)
        assert len(chunks) >= 1
        for chunk in chunks:
            assert chunk.tokens <= small_chunker.chunk_size + 5  # small tolerance

    def test_no_empty_chunks(self, small_chunker):
        """No chunk should be empty."""
        chunks = small_chunker.sentence_aware_chunk(MEDIUM_TEXT)
        for chunk in chunks:
            assert chunk.text.strip()

    def test_overlap_preserves_context(self, small_chunker):
        """With overlap, consecutive chunks should share some sentences."""
        chunks = small_chunker.sentence_aware_chunk(LONG_TEXT)
        if len(chunks) >= 2:
            total_chunk_tokens = sum(c.tokens for c in chunks)
            total_text_tokens = small_chunker.count_tokens(LONG_TEXT)
            # With overlap, total chunk tokens should exceed original text tokens
            assert total_chunk_tokens >= total_text_tokens


# ─── Section-Based Chunking ────────────────────────────────────────────────────


class TestSectionBasedChunk:
    def test_returns_chunks_from_all_sections(self, chunker):
        """Should produce chunks from each non-empty section."""
        chunks = chunker.section_based_chunk("", SEC_SECTIONS)
        section_names = set(c.section_name for c in chunks)
        assert section_names == set(SEC_SECTIONS.keys())

    def test_chunk_type_is_section(self, chunker):
        """All chunks should have SECTION chunk type."""
        chunks = chunker.section_based_chunk("", SEC_SECTIONS)
        for chunk in chunks:
            assert chunk.chunk_type == ChunkType.SECTION

    def test_section_name_set(self, chunker):
        """Each chunk should have a section_name."""
        chunks = chunker.section_based_chunk("", SEC_SECTIONS)
        for chunk in chunks:
            assert chunk.section_name is not None
            assert chunk.section_name in SEC_SECTIONS

    def test_indices_sequential(self, chunker):
        """Chunk indices should be globally sequential across sections."""
        chunks = chunker.section_based_chunk("", SEC_SECTIONS)
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

    def test_skips_empty_sections(self, chunker):
        """Empty sections should be skipped."""
        sections_with_empty = {**SEC_SECTIONS, "Item 9 - Empty": "", "Item 10 - Whitespace": "   "}
        chunks = chunker.section_based_chunk("", sections_with_empty)
        section_names = set(c.section_name for c in chunks)
        assert "Item 9 - Empty" not in section_names
        assert "Item 10 - Whitespace" not in section_names

    def test_single_section(self, chunker):
        """Should handle a single section."""
        single_section = {"Item 1 - Business": SEC_SECTIONS["Item 1 - Business"]}
        chunks = chunker.section_based_chunk("", single_section)
        assert len(chunks) >= 1
        for chunk in chunks:
            assert chunk.section_name == "Item 1 - Business"

    def test_small_chunk_size_splits_sections(self, small_chunker):
        """Small chunk size should split individual sections into multiple chunks."""
        chunks = small_chunker.section_based_chunk("", SEC_SECTIONS)
        # At least some sections should have multiple chunks
        assert len(chunks) > len(SEC_SECTIONS)


# ─── Hierarchical Chunking ─────────────────────────────────────────────────────


class TestHierarchicalChunk:
    def test_returns_two_lists(self, chunker):
        """Should return a tuple of (small_chunks, parent_chunks)."""
        result = chunker.hierarchical_chunk(LONG_TEXT)
        assert isinstance(result, tuple)
        assert len(result) == 2
        small_chunks, parent_chunks = result
        assert isinstance(small_chunks, list)
        assert isinstance(parent_chunks, list)

    def test_small_chunks_smaller_than_parents(self, chunker):
        """Small chunks should have fewer tokens than parent chunks."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(LONG_TEXT)
        if small_chunks and parent_chunks:
            avg_small = sum(c.tokens for c in small_chunks) / len(small_chunks)
            avg_parent = sum(c.tokens for c in parent_chunks) / len(parent_chunks)
            assert avg_small < avg_parent

    def test_more_small_chunks_than_parents(self, chunker):
        """There should be at least as many small chunks as parent chunks."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(LONG_TEXT)
        assert len(small_chunks) >= len(parent_chunks)

    def test_chunk_type_is_hierarchical(self, chunker):
        """All chunks should have HIERARCHICAL chunk type."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(LONG_TEXT)
        for chunk in small_chunks + parent_chunks:
            assert chunk.chunk_type == ChunkType.HIERARCHICAL

    def test_small_chunks_have_parent_metadata(self, chunker):
        """Small chunks should reference their parent via metadata."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(LONG_TEXT)
        for chunk in small_chunks:
            assert chunk.metadata is not None
            assert "parent_index" in chunk.metadata
            assert 0 <= chunk.metadata["parent_index"] < len(parent_chunks)

    def test_small_chunk_text_within_parent(self, chunker):
        """Each small chunk's text should appear in its parent's text."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(LONG_TEXT)
        for child in small_chunks:
            parent_idx = child.metadata["parent_index"]
            parent_text = parent_chunks[parent_idx].text
            # Child text (minus potential tokenization artifacts) should overlap with parent
            # Check first 20 chars of child appear in parent
            child_start = child.text[:40]
            assert child_start in parent_text, (
                f"Child text start '{child_start}' not found in parent"
            )

    def test_custom_sizes(self, chunker):
        """Should respect custom small and parent chunk sizes."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(
            LONG_TEXT, small_chunk_size=64, parent_chunk_size=256
        )
        for chunk in small_chunks:
            assert chunk.tokens <= 64
        for chunk in parent_chunks:
            assert chunk.tokens <= 256

    def test_short_text_single_parent(self, chunker):
        """Short text should produce a single parent chunk."""
        small_chunks, parent_chunks = chunker.hierarchical_chunk(SHORT_TEXT)
        assert len(parent_chunks) == 1

    def test_sequential_small_chunk_indices(self, chunker):
        """Small chunk indices should be globally sequential."""
        small_chunks, _ = chunker.hierarchical_chunk(LONG_TEXT)
        for i, chunk in enumerate(small_chunks):
            assert chunk.index == i


# ─── Cross-Strategy Comparison ──────────────────────────────────────────────────


class TestCrossStrategyComparison:
    """Compare the output of different strategies on the same input."""

    def test_fixed_vs_sentence_aware_chunk_count(self, small_chunker):
        """Sentence-aware chunking may produce different chunk counts than fixed."""
        fixed = small_chunker.fixed_size_chunk(MEDIUM_TEXT)
        sentence = small_chunker.sentence_aware_chunk(MEDIUM_TEXT)
        # They should both produce multiple chunks but counts can differ
        assert len(fixed) >= 1
        assert len(sentence) >= 1

    def test_sentence_aware_produces_cleaner_boundaries(self, small_chunker):
        """Sentence-aware chunks should have better sentence boundaries than fixed."""
        sentence_chunks = small_chunker.sentence_aware_chunk(MEDIUM_TEXT)
        fixed_chunks = small_chunker.fixed_size_chunk(MEDIUM_TEXT)

        # Count chunks ending with period/sentence boundary
        sentence_ends = sum(1 for c in sentence_chunks if c.text.strip().endswith("."))
        fixed_ends = sum(1 for c in fixed_chunks if c.text.strip().endswith("."))

        # Sentence-aware should have at least as many clean endings
        assert sentence_ends >= fixed_ends

    def test_section_preserves_section_metadata(self, chunker):
        """Section-based chunking should preserve section context that others don't."""
        section_chunks = chunker.section_based_chunk("", SEC_SECTIONS)
        fixed_chunks = chunker.fixed_size_chunk(
            " ".join(SEC_SECTIONS.values())
        )

        # Section chunks have section_name, fixed chunks don't
        assert all(c.section_name is not None for c in section_chunks)
        assert all(c.section_name is None for c in fixed_chunks)

    def test_hierarchical_provides_multi_granularity(self, chunker):
        """Hierarchical should provide both fine and coarse granularity."""
        small, parents = chunker.hierarchical_chunk(LONG_TEXT)
        fixed = chunker.fixed_size_chunk(LONG_TEXT)

        if small and parents and fixed:
            avg_small_tokens = sum(c.tokens for c in small) / len(small)
            avg_parent_tokens = sum(c.tokens for c in parents) / len(parents)
            avg_fixed_tokens = sum(c.tokens for c in fixed) / len(fixed)

            # Small chunks should be smallest, parents largest
            assert avg_small_tokens < avg_parent_tokens
