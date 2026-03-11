"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "RAGSmith"
    app_version: str = "0.1.0"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_prefix: str = "/api"
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "ragsmith"
    postgres_password: str = "ragsmith"
    postgres_db: str = "ragsmith"

    @property
    def postgres_url(self) -> str:
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def postgres_url_sync(self) -> str:
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    # Qdrant
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection: str = "ragsmith_embeddings"

    @property
    def qdrant_url(self) -> str:
        return f"http://{self.qdrant_host}:{self.qdrant_port}"

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # Neo4j
    neo4j_host: str = "localhost"
    neo4j_port: int = 7687
    neo4j_user: str = "neo4j"
    neo4j_password: str = "ragsmith123"

    @property
    def neo4j_url(self) -> str:
        return f"bolt://{self.neo4j_host}:{self.neo4j_port}"

    # OpenAI
    openai_api_key: Optional[str] = None
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4-turbo"

    # Anthropic
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-sonnet-4-20250514"

    # Ollama (local LLM)
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = "nomic-embed-text"
    ollama_chat_model: str = "llama3.2"

    # Embedding provider: "openai" or "ollama"
    embedding_provider: str = "ollama"
    embedding_model: str = "nomic-embed-text"  # Default to Ollama model

    # LLM provider: "openai", "anthropic", or "ollama"
    llm_provider: str = "ollama"

    # RAG Settings
    default_top_k: int = 5
    default_chunk_size: int = 512
    default_chunk_overlap: int = 50
    strategy_timeout: int = 120  # seconds (some strategies need >60s with Ollama)
    max_concurrent_strategies: int = 6

    # Reranker Settings
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    reranker_initial_top_k: int = 20
    reranker_final_top_k: int = 5

    # Parent Document Settings
    parent_doc_collection: str = "ragsmith_hierarchical"
    parent_chunk_size: int = 512
    child_chunk_size: int = 128

    # Multi-Query Settings
    multi_query_variations: int = 2
    multi_query_per_variation_top_k: int = 10

    # Semantic Chunking Settings
    semantic_similarity_threshold: float = 0.75
    semantic_initial_top_k: int = 20

    # SEC EDGAR
    sec_user_agent: str = "RAGSmith research@example.com"
    sec_rate_limit: int = 10  # requests per second


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
