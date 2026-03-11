"""Semantic Chunking RAG Strategy.

Instead of using fixed-size chunks as-is, this strategy re-groups retrieved
chunks by semantic similarity. Chunks that are semantically close are merged
into coherent groups, providing the LLM with more contextually complete passages.

Pipeline:
1. Vector search top-20 candidates
2. Re-embed all 20 chunks
3. Compute pairwise cosine similarity matrix
4. Greedy merge chunks where similarity > threshold into groups
5. Return top-5 groups (by best chunk score)
6. LLM generation
"""

from typing import Optional

import numpy as np

from app.config import get_settings
from app.services.embedding import EmbeddingService
from app.services.llm import LLMService
from app.services.vector_store import VectorStoreService
from app.strategies.base import BaseRAGStrategy, RetrievalResult

settings = get_settings()


class SemanticChunkingRAGStrategy(BaseRAGStrategy):
    """RAG with semantic similarity-based chunk grouping."""

    name = "semantic_chunking"
    display_name = "Semantic Chunking RAG"
    description = "Groups retrieved chunks by semantic similarity before generation"
    category = "retrieval"
    requires_neo4j = False
    cost_multiplier = 1.5

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.llm_service = LLMService()

    @classmethod
    def default_config(cls) -> dict:
        config = super().default_config()
        config.update({
            "initial_top_k": settings.semantic_initial_top_k,
            "similarity_threshold": settings.semantic_similarity_threshold,
            "final_groups": 5,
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
                "name": "similarity_threshold",
                "type": "float",
                "default": 0.75,
                "description": "Cosine similarity threshold for grouping chunks",
                "min_value": 0.5,
                "max_value": 0.95,
            },
            {
                "name": "final_groups",
                "type": "int",
                "default": 5,
                "description": "Number of chunk groups to use for generation",
                "min_value": 1,
                "max_value": 10,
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
        """Retrieve and group chunks by semantic similarity."""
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

        # Step 2: Re-embed all retrieved chunks
        texts = [r["text"] for r in results]
        embeddings = await self.embedding_service.embed_batch(
            texts, model=self.config.get("embedding_model"),
        )

        # Step 3: Compute cosine similarity matrix
        emb_matrix = np.array(embeddings)
        norms = np.linalg.norm(emb_matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)  # avoid division by zero
        normalized = emb_matrix / norms
        sim_matrix = normalized @ normalized.T

        # Step 4: Greedy grouping
        threshold = self.config.get("similarity_threshold", 0.75)
        groups = self._greedy_group(results, sim_matrix, threshold)

        # Step 5: Sort groups by best chunk score, take top N
        final_groups = self.config.get("final_groups", 5)
        groups.sort(key=lambda g: max(r["score"] for r in g), reverse=True)
        top_groups = groups[:final_groups]

        # Convert groups to RetrievalResults (merge text within each group)
        merged_results = []
        for group in top_groups:
            # Sort chunks within group by their original score
            group.sort(key=lambda r: r["score"], reverse=True)
            merged_text = "\n\n".join(r["text"] for r in group)
            best = group[0]
            merged_results.append(RetrievalResult(
                chunk_id=best["id"],
                text=merged_text,
                score=best["score"],
                document_id=best.get("document_id"),
                section=best.get("section"),
                metadata={
                    **(best.get("metadata", {}) or {}),
                    "group_size": len(group),
                    "group_chunk_ids": [r["id"] for r in group],
                },
            ))

        return merged_results

    def _greedy_group(
        self,
        results: list[dict],
        sim_matrix: np.ndarray,
        threshold: float,
    ) -> list[list[dict]]:
        """Greedy grouping: assign each chunk to first compatible group."""
        groups: list[list[int]] = []  # lists of indices

        for i in range(len(results)):
            placed = False
            for group in groups:
                # Check if this chunk is similar enough to all group members
                if all(sim_matrix[i][j] >= threshold for j in group):
                    group.append(i)
                    placed = True
                    break
            if not placed:
                groups.append([i])

        # Convert index groups to result groups
        return [[results[i] for i in group] for group in groups]

    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """Generate answer using LLM with grouped context."""
        context_text = "\n\n---\n\n".join([
            f"[Source Group {i+1} ({chunk.metadata.get('group_size', 1)} chunks, score: {chunk.score:.3f})]\n{chunk.text}"
            for i, chunk in enumerate(context)
        ])

        prompt = f"""You are a helpful assistant analyzing SEC filings. Answer the question based ONLY on the provided context from SEC filings. The context chunks have been grouped by semantic similarity for coherence.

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
