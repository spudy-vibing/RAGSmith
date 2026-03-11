"""Embedding service for text vectorization.

Supports multiple providers:
- OpenAI: text-embedding-3-small, text-embedding-3-large
- Ollama: nomic-embed-text, mxbai-embed-large, all-minilm
"""

from typing import Optional

import httpx
import openai

from app.config import get_settings

settings = get_settings()


class OllamaEmbeddingClient:
    """Client for Ollama embeddings API."""

    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=60.0)

    async def embed(self, text: str, model: str) -> list[float]:
        """Generate embedding for a single text."""
        response = await self.client.post(
            f"{self.base_url}/api/embeddings",
            json={"model": model, "prompt": text},
        )
        response.raise_for_status()
        return response.json()["embedding"]

    async def embed_batch(self, texts: list[str], model: str) -> list[list[float]]:
        """Generate embeddings for multiple texts (sequential for Ollama)."""
        embeddings = []
        for text in texts:
            embedding = await self.embed(text, model)
            embeddings.append(embedding)
        return embeddings

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


class EmbeddingService:
    """Service for generating text embeddings.

    Supports both OpenAI and Ollama providers.
    """

    # Embedding dimensions by model
    DIMENSIONS = {
        # OpenAI
        "text-embedding-3-small": 1536,
        "text-embedding-3-large": 3072,
        "text-embedding-ada-002": 1536,
        # Ollama
        "nomic-embed-text": 768,
        "mxbai-embed-large": 1024,
        "all-minilm": 384,
        "llama3.2": 3072,  # Llama 3.2 embeddings
    }

    # Models that use Ollama
    OLLAMA_MODELS = {
        "nomic-embed-text",
        "mxbai-embed-large",
        "all-minilm",
        "llama3.2",
        "llama2",
        "mistral",
    }

    def __init__(self, provider: Optional[str] = None):
        """
        Initialize embedding service.

        Args:
            provider: "openai" or "ollama" (auto-detected from model if not specified)
        """
        self.provider = provider or settings.embedding_provider
        self.default_model = settings.embedding_model

        # Initialize clients
        self._openai_client = None
        self._ollama_client = None

    @property
    def openai_client(self):
        if self._openai_client is None:
            self._openai_client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        return self._openai_client

    @property
    def ollama_client(self):
        if self._ollama_client is None:
            self._ollama_client = OllamaEmbeddingClient(
                base_url=settings.ollama_base_url
            )
        return self._ollama_client

    def _is_ollama_model(self, model: str) -> bool:
        """Check if model should use Ollama."""
        return model in self.OLLAMA_MODELS or self.provider == "ollama"

    async def embed_text(
        self,
        text: str,
        model: Optional[str] = None,
    ) -> list[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed
            model: Embedding model to use

        Returns:
            Embedding vector as list of floats
        """
        model = model or self.default_model

        if self._is_ollama_model(model):
            return await self.ollama_client.embed(text, model)
        else:
            response = await self.openai_client.embeddings.create(
                input=text,
                model=model,
            )
            return response.data[0].embedding

    async def embed_batch(
        self,
        texts: list[str],
        model: Optional[str] = None,
        batch_size: int = 100,
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            model: Embedding model to use
            batch_size: Number of texts per API call (OpenAI only)

        Returns:
            List of embedding vectors
        """
        model = model or self.default_model

        if self._is_ollama_model(model):
            # Ollama processes one at a time
            return await self.ollama_client.embed_batch(texts, model)
        else:
            # OpenAI supports batching
            all_embeddings = []

            for i in range(0, len(texts), batch_size):
                batch = texts[i : i + batch_size]

                response = await self.openai_client.embeddings.create(
                    input=batch,
                    model=model,
                )

                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)

            return all_embeddings

    def get_embedding_dimension(self, model: Optional[str] = None) -> int:
        """Get the embedding dimension for a model."""
        model = model or self.default_model
        return self.DIMENSIONS.get(model, 768)  # Default to 768 for unknown models
