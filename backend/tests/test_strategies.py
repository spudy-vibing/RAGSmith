"""Tests for RAG strategy registry and base strategy."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.strategies.base import BaseRAGStrategy, RetrievalResult, StrategyResult
from app.strategies.registry import StrategyRegistry
from app.strategies.naive import NaiveRAGStrategy
from app.strategies.hybrid import HybridSearchRAGStrategy


class TestStrategyRegistry:
    """Tests for the strategy registry."""

    def test_register_strategy(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        assert registry.has_strategy("naive")

    def test_unregistered_strategy(self):
        registry = StrategyRegistry()
        assert not registry.has_strategy("nonexistent")

    def test_create_strategy(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        strategy = registry.create_strategy("naive")
        assert strategy is not None
        assert isinstance(strategy, NaiveRAGStrategy)

    def test_create_nonexistent_strategy(self):
        registry = StrategyRegistry()
        strategy = registry.create_strategy("nonexistent")
        assert strategy is None

    def test_create_strategy_with_config(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        strategy = registry.create_strategy("naive", {"top_k": 10})
        assert strategy.config["top_k"] == 10

    def test_list_strategies(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        registry.register(HybridSearchRAGStrategy)
        strategies = registry.list_strategies()
        assert len(strategies) == 2
        names = {s.name for s in strategies}
        assert "naive" in names
        assert "hybrid" in names

    def test_get_strategy_info(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        info = registry.get_strategy_info("naive")
        assert info is not None
        assert info.name == "naive"
        assert info.display_name == "Naive RAG"
        assert info.category == "basic"
        assert not info.requires_neo4j

    def test_get_strategy_info_nonexistent(self):
        registry = StrategyRegistry()
        info = registry.get_strategy_info("nonexistent")
        assert info is None

    def test_update_strategy_config(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        updated = registry.update_strategy_config("naive", {"top_k": 15})
        assert updated.parameters["top_k"] == 15

    def test_get_strategy_config(self):
        registry = StrategyRegistry()
        registry.register(NaiveRAGStrategy)
        config = registry.get_strategy_config("naive")
        assert config.strategy_name == "naive"
        assert "top_k" in config.parameters


class TestNaiveRAGStrategy:
    """Tests for naive RAG strategy."""

    def test_strategy_attributes(self):
        assert NaiveRAGStrategy.name == "naive"
        assert NaiveRAGStrategy.display_name == "Naive RAG"
        assert NaiveRAGStrategy.category == "basic"
        assert NaiveRAGStrategy.cost_multiplier == 1.0

    def test_default_config(self):
        config = NaiveRAGStrategy.default_config()
        assert "top_k" in config
        assert "similarity_threshold" in config
        assert config["similarity_threshold"] == 0.7

    def test_parameter_definitions(self):
        params = NaiveRAGStrategy.parameter_definitions()
        param_names = {p["name"] for p in params}
        assert "top_k" in param_names
        assert "temperature" in param_names
        assert "similarity_threshold" in param_names

    @pytest.mark.asyncio
    async def test_retrieve_mocked(self):
        """Test retrieve with mocked services."""
        with patch("app.strategies.naive.EmbeddingService") as mock_embed, \
             patch("app.strategies.naive.VectorStoreService") as mock_vs, \
             patch("app.strategies.naive.LLMService"):
            mock_embed.return_value.embed_text = AsyncMock(return_value=[0.1] * 768)
            mock_vs.return_value.search = AsyncMock(return_value=[
                {
                    "id": "chunk-1",
                    "text": "Test chunk text",
                    "score": 0.9,
                    "document_id": "doc-1",
                    "section": "item_1a",
                    "metadata": {},
                }
            ])

            strategy = NaiveRAGStrategy()
            results = await strategy.retrieve("What are Apple's risks?")

            assert len(results) == 1
            assert isinstance(results[0], RetrievalResult)
            assert results[0].chunk_id == "chunk-1"
            assert results[0].score == 0.9

    @pytest.mark.asyncio
    async def test_generate_mocked(self):
        """Test generate with mocked LLM."""
        with patch("app.strategies.naive.EmbeddingService"), \
             patch("app.strategies.naive.VectorStoreService"), \
             patch("app.strategies.naive.LLMService") as mock_llm:
            mock_llm.return_value.generate = AsyncMock(return_value={
                "content": "Apple faces supply chain risks.",
                "usage": {"input": 200, "output": 10, "total": 210},
            })

            strategy = NaiveRAGStrategy()
            context = [
                RetrievalResult(
                    chunk_id="c1",
                    text="Supply chain disruptions are a key risk.",
                    score=0.9,
                )
            ]
            answer, usage = await strategy.generate("What are Apple's risks?", context)

            assert "supply chain" in answer.lower()
            assert usage["total"] == 210

    @pytest.mark.asyncio
    async def test_execute_mocked(self):
        """Test full execute pipeline with mocked services."""
        with patch("app.strategies.naive.EmbeddingService") as mock_embed, \
             patch("app.strategies.naive.VectorStoreService") as mock_vs, \
             patch("app.strategies.naive.LLMService") as mock_llm:
            mock_embed.return_value.embed_text = AsyncMock(return_value=[0.1] * 768)
            mock_vs.return_value.search = AsyncMock(return_value=[
                {
                    "id": "chunk-1",
                    "text": "Risk factor text",
                    "score": 0.85,
                    "document_id": "doc-1",
                    "section": "item_1a",
                    "metadata": {},
                }
            ])
            mock_llm.return_value.generate = AsyncMock(return_value={
                "content": "The main risks include...",
                "usage": {"input": 300, "output": 20, "total": 320},
            })

            strategy = NaiveRAGStrategy()
            result = await strategy.execute("What are Apple's risks?")

            assert isinstance(result, StrategyResult)
            assert result.answer == "The main risks include..."
            assert len(result.retrieved_chunks) == 1
            assert result.execution_time > 0
            assert result.token_usage["total"] == 320
            assert result.cost >= 0


class TestHybridRAGStrategy:
    """Tests for hybrid search RAG strategy."""

    def test_strategy_attributes(self):
        assert HybridSearchRAGStrategy.name == "hybrid"
        assert HybridSearchRAGStrategy.category == "retrieval"

    def test_default_config(self):
        config = HybridSearchRAGStrategy.default_config()
        assert "vector_top_k" in config
        assert "bm25_top_k" in config
        assert "rrf_k" in config
        assert config["rrf_k"] == 60

    def test_parameter_definitions(self):
        params = HybridSearchRAGStrategy.parameter_definitions()
        param_names = {p["name"] for p in params}
        assert "vector_top_k" in param_names
        assert "bm25_top_k" in param_names
        assert "rrf_k" in param_names
        assert "final_top_k" in param_names


class TestBaseStrategy:
    """Tests for base strategy cost calculation."""

    def test_cost_calculation(self):
        """Cost is calculated from token usage."""
        with patch("app.strategies.naive.EmbeddingService"), \
             patch("app.strategies.naive.VectorStoreService"), \
             patch("app.strategies.naive.LLMService"):
            strategy = NaiveRAGStrategy()
            cost = strategy._calculate_cost({"input": 1000, "output": 100, "total": 1100})
            assert cost > 0
            assert isinstance(cost, float)

    def test_cost_zero_tokens(self):
        with patch("app.strategies.naive.EmbeddingService"), \
             patch("app.strategies.naive.VectorStoreService"), \
             patch("app.strategies.naive.LLMService"):
            strategy = NaiveRAGStrategy()
            cost = strategy._calculate_cost({"input": 0, "output": 0, "total": 0})
            assert cost == 0.0

    @pytest.mark.asyncio
    async def test_execute_with_timeout(self):
        """Strategy times out after configured duration."""
        with patch("app.strategies.naive.EmbeddingService") as mock_embed, \
             patch("app.strategies.naive.VectorStoreService"), \
             patch("app.strategies.naive.LLMService"):
            # Make embed_text hang
            async def slow_embed(*args, **kwargs):
                import asyncio
                await asyncio.sleep(10)
                return [0.1] * 768

            mock_embed.return_value.embed_text = slow_embed

            strategy = NaiveRAGStrategy()
            with pytest.raises(TimeoutError):
                await strategy.execute_with_timeout("test query", timeout=1)
