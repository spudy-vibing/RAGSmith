"""Multi-Query RAG Strategy.

Generates multiple query variations using the LLM, executes parallel retrieval
for each variation, then fuses results using Reciprocal Rank Fusion.

This helps when the original query might miss relevant documents due to
vocabulary mismatch or narrow phrasing.

Pipeline:
1. LLM generates N query variations
2. Parallel vector search for original + all variations
3. RRF fusion of all result sets
4. Top-5 from fused results
5. LLM generation
"""

import asyncio
import logging
import time
from typing import Optional

from app.config import get_settings
from app.services.bm25 import reciprocal_rank_fusion
from app.services.embedding import EmbeddingService
from app.services.llm import LLMService
from app.services.vector_store import VectorStoreService
from app.strategies.base import BaseRAGStrategy, RetrievalResult, StrategyResult

logger = logging.getLogger(__name__)
settings = get_settings()


class MultiQueryRAGStrategy(BaseRAGStrategy):
    """RAG with LLM-generated query variations and RRF fusion."""

    name = "multi_query"
    display_name = "Multi-Query RAG"
    description = "Generates query variations for broader retrieval, fused with RRF"
    category = "retrieval"
    requires_neo4j = False
    cost_multiplier = 2.0

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.llm_service = LLMService()

    @classmethod
    def default_config(cls) -> dict:
        config = super().default_config()
        config.update({
            "num_variations": settings.multi_query_variations,
            "per_variation_top_k": settings.multi_query_per_variation_top_k,
            "final_top_k": 5,
            "rrf_k": 60,
        })
        return config

    @classmethod
    def parameter_definitions(cls) -> list[dict]:
        return [
            {
                "name": "num_variations",
                "type": "int",
                "default": 2,
                "description": "Number of query variations to generate",
                "min_value": 1,
                "max_value": 4,
            },
            {
                "name": "per_variation_top_k",
                "type": "int",
                "default": 10,
                "description": "Results per query variation",
                "min_value": 5,
                "max_value": 20,
            },
            {
                "name": "final_top_k",
                "type": "int",
                "default": 5,
                "description": "Final number of chunks after RRF fusion",
                "min_value": 1,
                "max_value": 20,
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

    async def _generate_variations(self, query: str) -> list[str]:
        """Generate query variations using LLM."""
        num_variations = self.config.get("num_variations", 2)

        prompt = f"""Generate {num_variations} alternative versions of the following question about SEC filings. Each variation should approach the question from a different angle or use different terminology, while preserving the original intent.

Original question: {query}

Return ONLY the alternative questions, one per line, without numbering or prefixes."""

        response = await self.llm_service.generate(
            prompt=prompt,
            model=self.config.get("llm_model"),
            temperature=0.7,  # Higher temp for diversity
            max_tokens=200,
        )

        # Parse variations from response
        lines = [
            line.strip()
            for line in response["content"].strip().split("\n")
            if line.strip()
        ]

        # Take only the requested number
        return lines[:num_variations]

    async def _search_single_query(self, query: str) -> list[dict]:
        """Run vector search for a single query."""
        query_embedding = await self.embedding_service.embed_text(
            query, model=self.config.get("embedding_model"),
        )
        return await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.config.get("per_variation_top_k", 10),
            score_threshold=0.0,
        )

    async def retrieve(self, query: str) -> list[RetrievalResult]:
        """Retrieve using multiple query variations with RRF fusion."""
        # This is called by execute() but we store variations there
        # For standalone use, generate variations here
        variations = await self._generate_variations(query)
        all_queries = [query] + variations

        # Parallel retrieval for all queries
        all_results = await asyncio.gather(
            *[self._search_single_query(q) for q in all_queries]
        )

        # RRF fusion
        fused = reciprocal_rank_fusion(
            list(all_results),
            k=self.config.get("rrf_k", 60),
        )

        # Take top-K
        final_top_k = self.config.get("final_top_k", 5)
        top_results = fused[:final_top_k]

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
                },
            )
            for r in top_results
        ]

    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """Generate answer using LLM with fused context."""
        context_text = "\n\n---\n\n".join([
            f"[Source {i+1} (score: {chunk.score:.3f})]\n{chunk.text}"
            for i, chunk in enumerate(context)
        ])

        prompt = f"""You are a helpful assistant analyzing SEC filings. Answer the question based ONLY on the provided context from SEC filings. The context was retrieved using multiple query variations for comprehensive coverage.

If the context doesn't contain enough information to answer, say so.

Context from SEC filings:
{context_text}

Question: {query}

Answer:"""

        response = await self.llm_service.generate(
            prompt=prompt,
            model=self.config.get("llm_model"),
            temperature=self.config.get("temperature", 0.1),
            max_tokens=self.config.get("max_tokens", 500),
        )

        return response["content"], response["usage"]

    async def execute(self, query: str) -> StrategyResult:
        """Execute with debug_info tracking query variations."""
        start_time = time.time()

        # Generate variations
        variations = await self._generate_variations(query)
        all_queries = [query] + variations

        # Parallel retrieval
        all_results = await asyncio.gather(
            *[self._search_single_query(q) for q in all_queries]
        )

        # RRF fusion
        fused = reciprocal_rank_fusion(
            list(all_results),
            k=self.config.get("rrf_k", 60),
        )

        # Take top-K
        final_top_k = self.config.get("final_top_k", 5)
        top_results = fused[:final_top_k]

        retrieved_chunks = [
            RetrievalResult(
                chunk_id=r["id"],
                text=r["text"],
                score=r.get("rrf_score", r.get("score", 0)),
                document_id=r.get("document_id"),
                section=r.get("section"),
                metadata={
                    **(r.get("metadata", {}) or {}),
                    "rrf_score": r.get("rrf_score"),
                },
            )
            for r in top_results
        ]

        # Generate
        answer, token_usage = await self.generate(query, retrieved_chunks)

        execution_time = time.time() - start_time
        cost = self._calculate_cost(token_usage)

        return StrategyResult(
            answer=answer,
            retrieved_chunks=retrieved_chunks,
            execution_time=execution_time,
            token_usage=token_usage,
            cost=cost,
            metrics={},
            debug_info={
                "query_variations": all_queries,
                "results_per_variation": [len(r) for r in all_results],
                "total_unique_after_fusion": len(fused),
            },
        )
