"""Shared test fixtures."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.database import get_db
from app.main import app

settings = get_settings()


@pytest.fixture
async def override_db():
    """Override DB dependency with a per-test engine to avoid asyncpg loop conflicts."""
    engine = create_async_engine(
        settings.postgres_url,
        echo=False,
        pool_size=1,
        max_overflow=0,
    )
    session_maker = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def override():
        async with session_maker() as session:
            try:
                yield session
            finally:
                await session.close()

    app.dependency_overrides[get_db] = override
    yield
    app.dependency_overrides.pop(get_db, None)
    await engine.dispose()


@pytest.fixture
def settings_fixture():
    """Get test settings."""
    return get_settings()


@pytest.fixture
def mock_embedding_service():
    """Mock embedding service that returns fake 768-dim vectors."""
    with patch("app.services.embedding.EmbeddingService") as mock_cls:
        instance = mock_cls.return_value
        instance.embed_text = AsyncMock(return_value=[0.1] * 768)
        instance.embed_batch = AsyncMock(
            side_effect=lambda texts, **kw: [[0.1] * 768 for _ in texts]
        )
        instance.get_embedding_dimension = MagicMock(return_value=768)
        yield instance


@pytest.fixture
def mock_vector_store():
    """Mock vector store that returns fake search results."""
    with patch("app.services.vector_store.VectorStoreService") as mock_cls:
        instance = mock_cls.return_value
        instance.search = AsyncMock(
            return_value=[
                {
                    "id": "chunk-1",
                    "text": "Apple reported revenue of $394 billion in fiscal year 2023.",
                    "score": 0.92,
                    "document_id": "doc-1",
                    "section": "item_7",
                    "metadata": {"company": "AAPL"},
                },
                {
                    "id": "chunk-2",
                    "text": "Key risk factors include supply chain disruptions and competition.",
                    "score": 0.87,
                    "document_id": "doc-1",
                    "section": "item_1a",
                    "metadata": {"company": "AAPL"},
                },
            ]
        )
        yield instance


@pytest.fixture
def mock_llm_service():
    """Mock LLM service that returns a fake response."""
    with patch("app.services.llm.LLMService") as mock_cls:
        instance = mock_cls.return_value
        instance.generate = AsyncMock(
            return_value={
                "content": "Based on the SEC filings, Apple's main risk factors include supply chain disruptions and intense competition.",
                "usage": {"input": 500, "output": 30, "total": 530},
            }
        )
        yield instance
