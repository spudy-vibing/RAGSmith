"""Naive RAG Strategy - Baseline implementation."""

from typing import Optional

from app.services.embedding import EmbeddingService
from app.services.llm import LLMService
from app.services.vector_store import VectorStoreService
from app.strategies.base import BaseRAGStrategy, RetrievalResult


class NaiveRAGStrategy(BaseRAGStrategy):
    """
    Naive/Baseline RAG implementation.

    Pipeline:
    1. Query -> Embedding
    2. Vector similarity search (top-K)
    3. Retrieved chunks -> Context
    4. LLM generation

    This is the simplest RAG approach, useful as a baseline for comparison.
    """

    name = "naive"
    display_name = "Naive RAG"
    description = "Baseline RAG with simple vector similarity search"
    category = "basic"
    requires_neo4j = False
    cost_multiplier = 1.0

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.llm_service = LLMService()

    @classmethod
    def default_config(cls) -> dict:
        """Default configuration for Naive RAG."""
        config = super().default_config()
        config.update({
            "similarity_threshold": 0.3,
        })
        return config

    @classmethod
    def parameter_definitions(cls) -> list[dict]:
        """Parameter definitions for Naive RAG."""
        params = super().parameter_definitions()
        params.append({
            "name": "similarity_threshold",
            "type": "float",
            "default": 0.3,
            "description": "Minimum similarity score for retrieved chunks",
            "min_value": 0.0,
            "max_value": 1.0,
        })
        return params

    async def retrieve(self, query: str) -> list[RetrievalResult]:
        """
        Retrieve relevant chunks using vector similarity.

        Args:
            query: User's question

        Returns:
            List of retrieved chunks with scores
        """
        # Embed the query
        query_embedding = await self.embedding_service.embed_text(
            query,
            model=self.config.get("embedding_model"),
        )

        # Search vector store
        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.config.get("top_k", 5),
            score_threshold=self.config.get("similarity_threshold", 0.7),
        )

        # Convert to RetrievalResult
        return [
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

    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """
        Generate answer using LLM with retrieved context.

        Args:
            query: User's question
            context: Retrieved chunks

        Returns:
            Tuple of (answer, token_usage)
        """
        # Build context string
        context_text = "\n\n---\n\n".join([
            f"[Source {i+1}]\n{chunk.text}"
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
        return f"""You are a helpful assistant analyzing SEC filings. Answer the question based ONLY on the provided context from SEC filings. If the context doesn't contain enough information to answer, say so.

Context from SEC filings:
{context}

Question: {query}

Answer:"""
