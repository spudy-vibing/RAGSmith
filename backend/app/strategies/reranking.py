"""Reranking RAG Strategy.

Uses a cross-encoder to rerank initial vector search results. Cross-encoders
jointly encode (query, document) pairs, producing more accurate relevance
scores than bi-encoder cosine similarity alone.

Pipeline:
1. Vector search top-20 candidates
2. Cross-encoder reranks all 20
3. Take top-5 by rerank score
4. LLM generation
"""

from typing import Optional

from app.config import get_settings
from app.services.embedding import EmbeddingService
from app.services.llm import LLMService
from app.services.reranker import RerankerService
from app.services.vector_store import VectorStoreService
from app.strategies.base import BaseRAGStrategy, RetrievalResult

settings = get_settings()


class RerankingRAGStrategy(BaseRAGStrategy):
    """RAG with cross-encoder reranking of initial retrieval."""

    name = "reranking"
    display_name = "Reranking RAG"
    description = "Reranks vector search results using a cross-encoder for better relevance"
    category = "retrieval"
    requires_neo4j = False
    cost_multiplier = 1.2

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.llm_service = LLMService()
        self.reranker = RerankerService()

    @classmethod
    def default_config(cls) -> dict:
        config = super().default_config()
        config.update({
            "initial_top_k": settings.reranker_initial_top_k,
            "final_top_k": settings.reranker_final_top_k,
        })
        return config

    @classmethod
    def parameter_definitions(cls) -> list[dict]:
        return [
            {
                "name": "initial_top_k",
                "type": "int",
                "default": 20,
                "description": "Number of initial candidates from vector search",
                "min_value": 10,
                "max_value": 50,
            },
            {
                "name": "final_top_k",
                "type": "int",
                "default": 5,
                "description": "Number of results after reranking",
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

    async def retrieve(self, query: str) -> list[RetrievalResult]:
        """Retrieve top candidates then rerank with cross-encoder."""
        # Step 1: Vector search for initial candidates
        query_embedding = await self.embedding_service.embed_text(
            query, model=self.config.get("embedding_model"),
        )
        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.config.get("initial_top_k", 20),
            score_threshold=0.0,
        )

        if not results:
            return []

        # Convert to RetrievalResult for reranker
        initial_results = [
            RetrievalResult(
                chunk_id=r["id"],
                text=r["text"],
                score=r["score"],
                document_id=r.get("document_id"),
                section=r.get("section"),
                metadata=r.get("metadata"),
            )
            for r in results
        ]

        # Step 2: Rerank with cross-encoder
        reranked = await self.reranker.rerank(
            query=query,
            results=initial_results,
            top_k=self.config.get("final_top_k", 5),
        )

        return reranked

    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """Generate answer using LLM with reranked context."""
        context_text = "\n\n---\n\n".join([
            f"[Source {i+1} (rerank score: {chunk.score:.3f})]\n{chunk.text}"
            for i, chunk in enumerate(context)
        ])

        prompt = f"""You are a helpful assistant analyzing SEC filings. Answer the question based ONLY on the provided context from SEC filings. The context has been reranked by relevance using a cross-encoder model.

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
