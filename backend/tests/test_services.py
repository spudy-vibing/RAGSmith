"""Tests for backend services (embedding, LLM, vector store)."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.embedding import EmbeddingService, OllamaEmbeddingClient
from app.services.llm import LLMService
from app.services.vector_store import VectorStoreService


class TestEmbeddingService:
    """Tests for embedding service."""

    def test_default_provider_is_ollama(self):
        service = EmbeddingService()
        assert service.provider == "ollama"

    def test_explicit_provider(self):
        service = EmbeddingService(provider="openai")
        assert service.provider == "openai"

    def test_embedding_dimensions(self):
        service = EmbeddingService()
        assert service.get_embedding_dimension("nomic-embed-text") == 768
        assert service.get_embedding_dimension("mxbai-embed-large") == 1024
        assert service.get_embedding_dimension("text-embedding-3-small") == 1536
        # Unknown model defaults to 768
        assert service.get_embedding_dimension("unknown-model") == 768

    def test_is_ollama_model(self):
        service = EmbeddingService(provider="ollama")
        assert service._is_ollama_model("nomic-embed-text") is True
        assert service._is_ollama_model("mxbai-embed-large") is True
        # Provider is ollama, so even OpenAI model names route to ollama
        assert service._is_ollama_model("text-embedding-3-small") is True

    def test_is_ollama_model_openai_provider(self):
        service = EmbeddingService(provider="openai")
        assert service._is_ollama_model("text-embedding-3-small") is False
        # But ollama models are still detected
        assert service._is_ollama_model("nomic-embed-text") is True

    @pytest.mark.asyncio
    async def test_embed_text_ollama(self):
        """Ollama embed_text uses OllamaEmbeddingClient."""
        service = EmbeddingService(provider="ollama")
        mock_client = MagicMock()
        mock_client.embed = AsyncMock(return_value=[0.1] * 768)
        service._ollama_client = mock_client

        result = await service.embed_text("test text", model="nomic-embed-text")

        assert len(result) == 768
        mock_client.embed.assert_called_once_with("test text", "nomic-embed-text")

    @pytest.mark.asyncio
    async def test_embed_batch_ollama(self):
        """Ollama embed_batch processes texts sequentially."""
        service = EmbeddingService(provider="ollama")
        mock_client = MagicMock()
        mock_client.embed_batch = AsyncMock(
            return_value=[[0.1] * 768, [0.2] * 768]
        )
        service._ollama_client = mock_client

        texts = ["text one", "text two"]
        result = await service.embed_batch(texts, model="nomic-embed-text")

        assert len(result) == 2
        assert len(result[0]) == 768


class TestLLMService:
    """Tests for LLM service."""

    def test_is_ollama_model(self):
        service = LLMService()
        assert service._is_ollama_model("llama3.2") is True
        assert service._is_ollama_model("qwen2.5") is True
        assert service._is_ollama_model("qwen2.5:14b") is True  # With tag

    @pytest.mark.asyncio
    async def test_generate_ollama(self):
        """Generate routes to Ollama for ollama models."""
        service = LLMService()
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "message": {"content": "Test answer"},
            "eval_count": 20,
            "prompt_eval_count": 100,
        }
        mock_response.raise_for_status = MagicMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        service._http_client = mock_client

        result = await service._generate_ollama(
            prompt="What are Apple's risks?",
            model="llama3.2",
            temperature=0.1,
            max_tokens=500,
            system_prompt=None,
        )

        assert result["content"] == "Test answer"
        assert "usage" in result
        assert result["usage"]["input"] == 100
        assert result["usage"]["output"] == 20

    @pytest.mark.asyncio
    async def test_generate_routes_to_ollama(self):
        """generate() routes to _generate_ollama for ollama provider."""
        service = LLMService()
        service._generate_ollama = AsyncMock(return_value={
            "content": "Ollama response",
            "usage": {"input": 50, "output": 10, "total": 60},
        })

        result = await service.generate(
            prompt="test",
            model="llama3.2",
        )

        assert result["content"] == "Ollama response"
        service._generate_ollama.assert_called_once()


class TestVectorStoreService:
    """Tests for vector store service."""

    def test_default_collection_name(self):
        service = VectorStoreService()
        assert service.collection_name == "ragsmith_embeddings"

    def test_custom_collection_name(self):
        service = VectorStoreService(collection_name="test_collection")
        assert service.collection_name == "test_collection"

    @pytest.mark.asyncio
    async def test_search_returns_results(self):
        """Search returns formatted results from Qdrant."""
        service = VectorStoreService()

        mock_point = MagicMock()
        mock_point.id = "point-1"
        mock_point.score = 0.9
        mock_point.payload = {
            "text": "Sample text",
            "document_id": "doc-1",
            "section": "item_1a",
            "company": "AAPL",
        }

        mock_result = MagicMock()
        mock_result.points = [mock_point]

        with patch("app.services.vector_store.get_qdrant") as mock_get:
            mock_client = AsyncMock()
            mock_client.query_points = AsyncMock(return_value=mock_result)
            mock_get.return_value = mock_client

            results = await service.search(
                query_embedding=[0.1] * 768,
                top_k=5,
            )

        assert len(results) == 1
        assert results[0]["id"] == "point-1"
        assert results[0]["text"] == "Sample text"
        assert results[0]["score"] == 0.9
        assert results[0]["document_id"] == "doc-1"
        assert results[0]["metadata"]["company"] == "AAPL"
