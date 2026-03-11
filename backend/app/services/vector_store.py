"""Vector store service for Qdrant operations."""

from typing import Any, Optional
from uuid import uuid4

from qdrant_client.models import Distance, PointStruct, VectorParams

from app.config import get_settings
from app.database import get_qdrant
from app.services.embedding import EmbeddingService

settings = get_settings()


class VectorStoreService:
    """Service for vector storage and retrieval using Qdrant."""

    def __init__(self, collection_name: Optional[str] = None):
        self.collection_name = collection_name or settings.qdrant_collection
        self._embedding_service = None

    @property
    def embedding_service(self):
        if self._embedding_service is None:
            self._embedding_service = EmbeddingService()
        return self._embedding_service

    async def ensure_collection(self, dimension: Optional[int] = None) -> None:
        """Ensure the collection exists with proper configuration."""
        client = await get_qdrant()

        # Use embedding service dimension if not specified
        if dimension is None:
            dimension = self.embedding_service.get_embedding_dimension()

        collections = await client.get_collections()
        collection_names = [c.name for c in collections.collections]

        if self.collection_name not in collection_names:
            await client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=dimension,
                    distance=Distance.COSINE,
                ),
            )

    async def recreate_collection(self, dimension: Optional[int] = None) -> None:
        """Delete and recreate collection with new dimension."""
        client = await get_qdrant()

        if dimension is None:
            dimension = self.embedding_service.get_embedding_dimension()

        # Delete if exists
        collections = await client.get_collections()
        collection_names = [c.name for c in collections.collections]

        if self.collection_name in collection_names:
            await client.delete_collection(self.collection_name)

        # Create fresh
        await client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=dimension,
                distance=Distance.COSINE,
            ),
        )

    async def upsert(
        self,
        embeddings: list[list[float]],
        texts: list[str],
        metadatas: Optional[list[dict]] = None,
        ids: Optional[list[str]] = None,
    ) -> list[str]:
        """
        Insert or update vectors in the collection.

        Args:
            embeddings: List of embedding vectors
            texts: List of corresponding texts
            metadatas: Optional list of metadata dicts
            ids: Optional list of IDs (generated if not provided)

        Returns:
            List of point IDs
        """
        client = await get_qdrant()

        if ids is None:
            ids = [str(uuid4()) for _ in embeddings]

        if metadatas is None:
            metadatas = [{} for _ in embeddings]

        points = [
            PointStruct(
                id=id_,
                vector=embedding,
                payload={"text": text, **metadata},
            )
            for id_, embedding, text, metadata in zip(
                ids, embeddings, texts, metadatas
            )
        ]

        await client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

        return ids

    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        score_threshold: float = 0.0,
        filter_conditions: Optional[dict] = None,
    ) -> list[dict]:
        """
        Search for similar vectors.

        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            score_threshold: Minimum similarity score
            filter_conditions: Optional Qdrant filter

        Returns:
            List of results with id, text, score, and metadata
        """
        client = await get_qdrant()

        results = await client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            limit=top_k,
            score_threshold=score_threshold,
            query_filter=filter_conditions,
            with_payload=True,
        )

        return [
            {
                "id": str(point.id),
                "text": point.payload.get("text", ""),
                "score": point.score,
                "document_id": point.payload.get("document_id"),
                "section": point.payload.get("section"),
                "metadata": {
                    k: v
                    for k, v in point.payload.items()
                    if k not in ["text", "document_id", "section"]
                },
            }
            for point in results.points
        ]

    async def get_points_by_ids(
        self,
        ids: list[str],
        with_payload: bool = True,
        with_vectors: bool = False,
    ) -> list[dict]:
        """
        Retrieve specific points by their IDs.

        Args:
            ids: List of point IDs to retrieve
            with_payload: Include payload data
            with_vectors: Include vector data

        Returns:
            List of point dicts with id, text, and metadata
        """
        if not ids:
            return []

        client = await get_qdrant()

        points = await client.retrieve(
            collection_name=self.collection_name,
            ids=ids,
            with_payload=with_payload,
            with_vectors=with_vectors,
        )

        return [
            {
                "id": str(point.id),
                "text": point.payload.get("text", "") if point.payload else "",
                "document_id": point.payload.get("document_id") if point.payload else None,
                "section": point.payload.get("section") if point.payload else None,
                "metadata": {
                    k: v
                    for k, v in (point.payload or {}).items()
                    if k not in ["text", "document_id", "section"]
                },
            }
            for point in points
        ]

    async def delete(self, ids: list[str]) -> None:
        """Delete vectors by ID."""
        client = await get_qdrant()

        await client.delete(
            collection_name=self.collection_name,
            points_selector=ids,
        )

    async def get_all_chunks(
        self,
        collection_name: Optional[str] = None,
        limit: int = 100000,
    ) -> list[dict]:
        """
        Retrieve all chunks from a collection (for BM25 index building).

        Uses Qdrant scroll API to paginate through all points.
        """
        client = await get_qdrant()
        col = collection_name or self.collection_name

        all_chunks = []
        offset = None
        batch_size = min(limit, 1000)

        while len(all_chunks) < limit:
            results, next_offset = await client.scroll(
                collection_name=col,
                limit=batch_size,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            for point in results:
                all_chunks.append({
                    "id": str(point.id),
                    "text": point.payload.get("text", ""),
                    "document_id": point.payload.get("document_id"),
                    "section": point.payload.get("section"),
                    "metadata": {
                        k: v
                        for k, v in point.payload.items()
                        if k not in ["text", "document_id", "section"]
                    },
                })

            if next_offset is None or not results:
                break
            offset = next_offset

        return all_chunks[:limit]

    async def get_collection_info(self) -> dict:
        """Get collection statistics."""
        client = await get_qdrant()

        info = await client.get_collection(self.collection_name)

        return {
            "name": self.collection_name,
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "status": info.status.value,
        }
