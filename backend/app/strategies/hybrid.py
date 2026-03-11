"""Hybrid Search RAG Strategy - BM25 + Vector with RRF fusion.

Hybrid search combines the strengths of:
- BM25 (keyword/lexical search): Good for exact matches, rare terms, acronyms
- Vector (semantic search): Good for meaning, synonyms, paraphrasing

The key insight is that these methods have different failure modes:
- BM25 fails when users use different words than documents
- Vector fails when exact terms matter (e.g., "AAPL" vs "apple")

Reciprocal Rank Fusion (RRF) combines rankings without needing to
normalize incompatible score scales (BM25 scores can be any positive
number, vector similarity is typically 0-1).

RRF Formula: score(d) = Σ 1/(k + rank(d)) for each ranking
where k=60 is a constant that prevents high-ranked items from
dominating too heavily.
"""

import asyncio
from typing import Optional

from app.config import get_settings
from app.services.bm25 import BM25Service, reciprocal_rank_fusion
from app.services.embedding import EmbeddingService

settings = get_settings()
from app.services.llm import LLMService
from app.services.vector_store import VectorStoreService
from app.strategies.base import BaseRAGStrategy, RetrievalResult


class HybridSearchRAGStrategy(BaseRAGStrategy):
    """
    Hybrid Search RAG combining BM25 and Vector search with RRF fusion.

    Pipeline:
    1. Query -> Parallel execution of:
       a) BM25 keyword search
       b) Vector similarity search
    2. Reciprocal Rank Fusion to combine rankings
    3. Top-K selection from fused results
    4. LLM generation

    Key parameters:
    - vector_top_k: Number of results from vector search
    - bm25_top_k: Number of results from BM25 search
    - final_top_k: Final number of chunks after fusion
    - rrf_k: RRF ranking constant (default 60)
    """

    name = "hybrid"
    display_name = "Hybrid Search RAG"
    description = "Combines BM25 keyword search with vector search using RRF fusion"
    category = "retrieval"
    requires_neo4j = False
    cost_multiplier = 1.0

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.llm_service = LLMService()
        self.bm25_service = BM25Service()
        self._bm25_initialized = False

    @classmethod
    def default_config(cls) -> dict:
        """Default configuration for Hybrid Search RAG."""
        config = super().default_config()
        config.update({
            "vector_top_k": 10,  # Retrieve more for fusion
            "bm25_top_k": 10,
            "final_top_k": 5,  # Final chunks after fusion
            "rrf_k": 60,  # RRF constant
            "similarity_threshold": 0.5,  # Lower threshold since we're fusing
            "collection_name": settings.qdrant_collection,
        })
        return config

    @classmethod
    def parameter_definitions(cls) -> list[dict]:
        """Parameter definitions for Hybrid Search RAG."""
        return [
            {
                "name": "vector_top_k",
                "type": "int",
                "default": 10,
                "description": "Number of results from vector search",
                "min_value": 5,
                "max_value": 50,
            },
            {
                "name": "bm25_top_k",
                "type": "int",
                "default": 10,
                "description": "Number of results from BM25 search",
                "min_value": 5,
                "max_value": 50,
            },
            {
                "name": "final_top_k",
                "type": "int",
                "default": 5,
                "description": "Number of chunks after fusion",
                "min_value": 1,
                "max_value": 20,
            },
            {
                "name": "rrf_k",
                "type": "int",
                "default": 60,
                "description": "RRF ranking constant (higher = more weight to lower ranks)",
                "min_value": 1,
                "max_value": 100,
            },
            {
                "name": "temperature",
                "type": "float",
                "default": 0.1,
                "description": "LLM temperature for generation",
                "min_value": 0.0,
                "max_value": 2.0,
            },
        ]

    async def _ensure_bm25_index(self) -> None:
        """
        Ensure BM25 index is built.

        In production, this would load from a persistent index.
        For now, we build on first use by fetching chunks from vector store.
        """
        if self._bm25_initialized:
            return

        collection_name = self.config.get("collection_name", "sec_filings")

        # Check if index already exists
        if self.bm25_service.get_index(collection_name):
            self._bm25_initialized = True
            return

        # Build index from vector store chunks
        # In production, this would be done during ingestion
        chunks = await self.vector_store.get_all_chunks(
            collection_name=collection_name, limit=100000
        )

        if chunks:
            documents = [
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "metadata": chunk.get("metadata", {}),
                }
                for chunk in chunks
            ]
            self.bm25_service.create_index(collection_name, documents)

        self._bm25_initialized = True

    async def _vector_search(self, query: str) -> list[dict]:
        """Perform vector similarity search."""
        query_embedding = await self.embedding_service.embed_text(
            query,
            model=self.config.get("embedding_model"),
        )

        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.config.get("vector_top_k", 10),
            score_threshold=self.config.get("similarity_threshold", 0.5),
        )

        return results

    async def _bm25_search(self, query: str) -> list[dict]:
        """Perform BM25 keyword search."""
        await self._ensure_bm25_index()

        collection_name = self.config.get("collection_name", "sec_filings")

        results = self.bm25_service.search(
            collection_name=collection_name,
            query=query,
            top_k=self.config.get("bm25_top_k", 10),
        )

        return results

    async def retrieve(self, query: str) -> list[RetrievalResult]:
        """
        Retrieve relevant chunks using hybrid search.

        Executes BM25 and vector search in parallel, then fuses
        results using Reciprocal Rank Fusion.

        Args:
            query: User's question

        Returns:
            List of retrieved chunks with scores
        """
        # Execute both searches in parallel
        vector_results, bm25_results = await asyncio.gather(
            self._vector_search(query),
            self._bm25_search(query),
        )

        # Fuse results using RRF
        fused_results = reciprocal_rank_fusion(
            [vector_results, bm25_results],
            k=self.config.get("rrf_k", 60),
        )

        # Take top-K after fusion
        final_top_k = self.config.get("final_top_k", 5)
        top_results = fused_results[:final_top_k]

        # Convert to RetrievalResult
        return [
            RetrievalResult(
                chunk_id=r["id"],
                text=r["text"],
                score=r.get("rrf_score", r.get("score", 0)),
                document_id=r.get("document_id"),
                section=r.get("section"),
                metadata={
                    **(r.get("metadata", {}) or {}),
                    "rrf_score": r.get("rrf_score"),
                    "original_score": r.get("original_score"),
                    "rank": r.get("rank"),
                },
            )
            for r in top_results
        ]

    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """
        Generate answer using LLM with retrieved context.

        Args:
            query: User's question
            context: Retrieved chunks from hybrid search

        Returns:
            Tuple of (answer, token_usage)
        """
        # Build context string
        context_text = "\n\n---\n\n".join([
            f"[Source {i+1} (score: {chunk.score:.3f})]\n{chunk.text}"
            for i, chunk in enumerate(context)
        ])

        # Build prompt
        prompt = self._build_prompt(query, context_text)

        # Generate with LLM
        response = await self.llm_service.generate(
            prompt=prompt,
            model=self.config.get("llm_model"),
            temperature=self.config.get("temperature", 0.1),
            max_tokens=self.config.get("max_tokens", 500),
        )

        return response["content"], response["usage"]

    def _build_prompt(self, query: str, context: str) -> str:
        """Build the prompt for the LLM."""
        return f"""You are a helpful assistant analyzing SEC filings. Answer the question based ONLY on the provided context from SEC filings. The context has been retrieved using both keyword and semantic search to ensure comprehensive coverage.

If the context doesn't contain enough information to answer, say so.

Context from SEC filings:
{context}

Question: {query}

Answer:"""
