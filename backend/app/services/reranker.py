"""Reranker service using cross-encoder models.

Cross-encoders score (query, document) pairs jointly, producing more accurate
relevance scores than bi-encoder similarity. The tradeoff is they can't be
pre-computed — each query requires scoring all candidates.

Uses sentence-transformers CrossEncoder with ms-marco-MiniLM-L-6-v2 (~80MB).
Model is downloaded on first use and cached locally.
"""

import asyncio
import logging
from typing import Optional

from app.config import get_settings
from app.strategies.base import RetrievalResult

logger = logging.getLogger(__name__)
settings = get_settings()

# Singleton cross-encoder instance
_cross_encoder = None
_cross_encoder_lock = asyncio.Lock()


async def _get_cross_encoder():
    """Get or initialize the singleton CrossEncoder."""
    global _cross_encoder
    if _cross_encoder is not None:
        return _cross_encoder

    async with _cross_encoder_lock:
        # Double-check after acquiring lock
        if _cross_encoder is not None:
            return _cross_encoder

        def _load_model():
            from sentence_transformers import CrossEncoder
            model_name = settings.reranker_model
            logger.info(f"Loading cross-encoder model: {model_name}")
            return CrossEncoder(model_name)

        loop = asyncio.get_event_loop()
        _cross_encoder = await loop.run_in_executor(None, _load_model)
        logger.info("Cross-encoder model loaded successfully")
        return _cross_encoder


class RerankerService:
    """Service for reranking retrieval results using a cross-encoder."""

    async def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_k: Optional[int] = None,
    ) -> list[RetrievalResult]:
        """
        Rerank retrieval results using cross-encoder scoring.

        Args:
            query: The search query
            results: Initial retrieval results to rerank
            top_k: Number of top results to return (default: reranker_final_top_k)

        Returns:
            Reranked list of RetrievalResult, sorted by cross-encoder score
        """
        if not results:
            return []

        top_k = top_k or settings.reranker_final_top_k
        model = await _get_cross_encoder()

        # Build (query, text) pairs for cross-encoder
        pairs = [(query, r.text) for r in results]

        # Run prediction in executor (CPU-bound)
        loop = asyncio.get_event_loop()
        scores = await loop.run_in_executor(
            None, lambda: model.predict(pairs).tolist()
        )

        # Attach scores and sort
        scored_results = []
        for result, rerank_score in zip(results, scores):
            scored_results.append(RetrievalResult(
                chunk_id=result.chunk_id,
                text=result.text,
                score=float(rerank_score),
                document_id=result.document_id,
                section=result.section,
                metadata={
                    **(result.metadata or {}),
                    "rerank_score": float(rerank_score),
                    "original_score": result.score,
                },
            ))

        # Sort by rerank score descending
        scored_results.sort(key=lambda r: r.score, reverse=True)

        return scored_results[:top_k]

    async def warmup(self) -> None:
        """Pre-load the cross-encoder model."""
        await _get_cross_encoder()
