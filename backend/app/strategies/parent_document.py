"""Parent Document RAG Strategy.

Searches small child chunks (128 tokens) for precision, then expands to
their parent chunks (512 tokens) for richer context. This gives the best
of both worlds: precise retrieval + comprehensive generation context.

Pipeline:
1. Search ragsmith_hierarchical collection (small children) top-10
2. Extract parent_chunk_id from each child's Qdrant payload
3. Deduplicate parents (keep best child score per parent)
4. Fetch parent texts from PostgreSQL
5. Return top-5 parents to LLM

Requires: Run scripts/ingest_hierarchical.py first to populate the
ragsmith_hierarchical collection and parent chunks in PostgreSQL.
"""

import logging
from typing import Optional

from sqlalchemy import select

from app.config import get_settings
from app.database import async_session_maker
from app.models.document import Chunk
from app.services.embedding import EmbeddingService
from app.services.llm import LLMService
from app.services.vector_store import VectorStoreService
from app.strategies.base import BaseRAGStrategy, RetrievalResult

logger = logging.getLogger(__name__)
settings = get_settings()


class ParentDocumentRAGStrategy(BaseRAGStrategy):
    """RAG with child-chunk retrieval expanded to parent-chunk context."""

    name = "parent_document"
    display_name = "Parent Document RAG"
    description = "Retrieves small chunks for precision, expands to parent chunks for context"
    category = "retrieval"
    requires_neo4j = False
    cost_multiplier = 1.0

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService(
            collection_name=settings.parent_doc_collection
        )
        self.llm_service = LLMService()

    @classmethod
    def default_config(cls) -> dict:
        config = super().default_config()
        config.update({
            "child_top_k": 15,
            "final_top_k": 5,
        })
        return config

    @classmethod
    def parameter_definitions(cls) -> list[dict]:
        return [
            {
                "name": "child_top_k",
                "type": "int",
                "default": 15,
                "description": "Number of child chunks to retrieve initially",
                "min_value": 5,
                "max_value": 30,
            },
            {
                "name": "final_top_k",
                "type": "int",
                "default": 5,
                "description": "Number of parent chunks to return",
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

    async def _check_collection_exists(self) -> bool:
        """Check if the hierarchical collection exists."""
        try:
            from app.database import get_qdrant
            client = await get_qdrant()
            collections = await client.get_collections()
            return settings.parent_doc_collection in [
                c.name for c in collections.collections
            ]
        except Exception:
            return False

    async def retrieve(self, query: str) -> list[RetrievalResult]:
        """Retrieve child chunks and expand to parent context."""
        # Check collection exists
        if not await self._check_collection_exists():
            raise RuntimeError(
                f"Collection '{settings.parent_doc_collection}' not found. "
                "Run 'python scripts/ingest_hierarchical.py' first."
            )

        # Step 1: Search children in hierarchical collection
        query_embedding = await self.embedding_service.embed_text(
            query, model=self.config.get("embedding_model"),
        )
        child_results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.config.get("child_top_k", 10),
            score_threshold=0.0,
        )

        if not child_results:
            return []

        # Step 2: Extract parent_chunk_ids and deduplicate
        # Keep the best child score per parent, and track child details
        parent_scores: dict[str, float] = {}
        parent_child_map: dict[str, list[str]] = {}
        parent_best_child_text: dict[str, str] = {}
        parent_ticker: dict[str, str] = {}

        for child in child_results:
            child_meta = child.get("metadata", {}) or {}
            parent_id = child_meta.get("parent_chunk_id")
            if not parent_id:
                continue

            score = child["score"]
            if parent_id not in parent_scores or score > parent_scores[parent_id]:
                parent_scores[parent_id] = score
                parent_best_child_text[parent_id] = child["text"]
                parent_ticker[parent_id] = child_meta.get("ticker", "")

            parent_child_map.setdefault(parent_id, []).append(child["id"])

        if not parent_scores:
            # Fallback: return child results directly if no parent mapping
            return [
                RetrievalResult(
                    chunk_id=r["id"],
                    text=r["text"],
                    score=r["score"],
                    document_id=r.get("document_id"),
                    section=r.get("section"),
                    metadata=r.get("metadata"),
                )
                for r in child_results[:self.config.get("final_top_k", 5)]
            ]

        # Step 3: Sort parents by best child score, take top N
        final_top_k = self.config.get("final_top_k", 5)
        sorted_parents = sorted(
            parent_scores.items(), key=lambda x: x[1], reverse=True
        )[:final_top_k]
        parent_ids = [pid for pid, _ in sorted_parents]

        # Step 4: Fetch parent texts from PostgreSQL
        async with async_session_maker() as db:
            result = await db.execute(
                select(Chunk).where(Chunk.id.in_(parent_ids))
            )
            parent_chunks = {c.id: c for c in result.scalars().all()}

        # Step 5: Build results in score order
        results = []
        for parent_id, score in sorted_parents:
            parent = parent_chunks.get(parent_id)
            if not parent:
                continue

            results.append(RetrievalResult(
                chunk_id=parent_id,
                text=parent.chunk_text,
                score=score,
                document_id=parent.document_id,
                section=parent.section_name,
                metadata={
                    "role": "parent",
                    "matched_children": parent_child_map.get(parent_id, []),
                    "child_score": score,
                    "child_count": parent.chunk_metadata.get("child_count", 0) if parent.chunk_metadata else 0,
                    "matched_child_text": parent_best_child_text.get(parent_id, ""),
                    "ticker": parent_ticker.get(parent_id, ""),
                },
            ))

        return results

    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """Generate answer using LLM with parent chunk context."""
        context_text = "\n\n---\n\n".join([
            f"[Source {i+1} (relevance: {chunk.score:.3f})]\n{chunk.text}"
            for i, chunk in enumerate(context)
        ])

        prompt = f"""You are a helpful assistant analyzing SEC filings. Answer the question based ONLY on the provided context. Each source is an expanded passage from an SEC filing that contains content relevant to the question.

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
