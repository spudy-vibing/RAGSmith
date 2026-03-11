"""Tests for strategy orchestrator."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.models.test import ResultStatus, Test, TestStatus, TestType
from app.services.orchestrator import StrategyOrchestrator
from app.strategies.base import RetrievalResult, StrategyResult


def _make_test(strategies=None):
    """Create a mock Test object."""
    test = MagicMock(spec=Test)
    test.id = "test-123"
    test.query = "What are Apple's risk factors?"
    test.strategies = strategies or ["naive"]
    test.configuration = None
    test.status = TestStatus.PENDING
    test.started_at = None
    test.completed_at = None
    return test


def _make_strategy_result():
    """Create a mock StrategyResult from strategy execution."""
    return StrategyResult(
        answer="Apple faces competition and supply chain risks.",
        retrieved_chunks=[
            RetrievalResult(
                chunk_id="c1",
                text="Risk factors include...",
                score=0.9,
                document_id="doc-1",
                section="item_1a",
            )
        ],
        execution_time=2.5,
        token_usage={"input": 400, "output": 30, "total": 430},
        cost=0.005,
        metrics={},
    )


class TestOrchestrator:
    """Tests for the StrategyOrchestrator."""

    @pytest.mark.asyncio
    async def test_execute_single_strategy(self):
        """Execute a single strategy successfully."""
        mock_db = AsyncMock()
        mock_strategy = MagicMock()
        mock_strategy.execute_with_timeout = AsyncMock(
            return_value=_make_strategy_result()
        )

        mock_registry = MagicMock()
        mock_registry.create_strategy = MagicMock(return_value=mock_strategy)

        test = _make_test(["naive"])

        with patch(
            "app.services.orchestrator.get_strategy_registry",
            return_value=mock_registry,
        ):
            orchestrator = StrategyOrchestrator(mock_db)
            result = await orchestrator.execute(test)

        assert result.status == TestStatus.COMPLETED
        assert result.completed_at is not None
        mock_db.add.assert_called()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_execute_multiple_strategies(self):
        """Execute multiple strategies in parallel."""
        mock_db = AsyncMock()
        mock_strategy = MagicMock()
        mock_strategy.execute_with_timeout = AsyncMock(
            return_value=_make_strategy_result()
        )

        mock_registry = MagicMock()
        mock_registry.create_strategy = MagicMock(return_value=mock_strategy)

        test = _make_test(["naive", "hybrid"])

        with patch(
            "app.services.orchestrator.get_strategy_registry",
            return_value=mock_registry,
        ):
            orchestrator = StrategyOrchestrator(mock_db)
            result = await orchestrator.execute(test)

        assert result.status == TestStatus.COMPLETED
        # Two strategies = two db.add() calls
        assert mock_db.add.call_count == 2

    @pytest.mark.asyncio
    async def test_execute_strategy_not_found(self):
        """Unknown strategy creates error result."""
        mock_db = AsyncMock()
        mock_registry = MagicMock()
        mock_registry.create_strategy = MagicMock(return_value=None)

        test = _make_test(["nonexistent"])

        with patch(
            "app.services.orchestrator.get_strategy_registry",
            return_value=mock_registry,
        ):
            orchestrator = StrategyOrchestrator(mock_db)
            result = await orchestrator.execute(test)

        assert result.status == TestStatus.COMPLETED
        # Should still add an error result
        added_result = mock_db.add.call_args[0][0]
        assert added_result.status == ResultStatus.ERROR
        assert "not found" in added_result.error_message

    @pytest.mark.asyncio
    async def test_execute_strategy_exception(self):
        """Strategy exception creates error result."""
        mock_db = AsyncMock()
        mock_strategy = MagicMock()
        mock_strategy.execute_with_timeout = AsyncMock(
            side_effect=RuntimeError("Ollama connection refused")
        )

        mock_registry = MagicMock()
        mock_registry.create_strategy = MagicMock(return_value=mock_strategy)

        test = _make_test(["naive"])

        with patch(
            "app.services.orchestrator.get_strategy_registry",
            return_value=mock_registry,
        ):
            orchestrator = StrategyOrchestrator(mock_db)
            result = await orchestrator.execute(test)

        assert result.status == TestStatus.COMPLETED
        added_result = mock_db.add.call_args[0][0]
        assert added_result.status == ResultStatus.ERROR
        assert "connection refused" in added_result.error_message.lower()

    @pytest.mark.asyncio
    async def test_progress_callback_called(self):
        """Progress callback is invoked during execution."""
        mock_db = AsyncMock()
        progress_events = []

        async def track_progress(event, test_id, data=None):
            progress_events.append(event)

        mock_strategy = MagicMock()
        mock_strategy.execute_with_timeout = AsyncMock(
            return_value=_make_strategy_result()
        )

        mock_registry = MagicMock()
        mock_registry.create_strategy = MagicMock(return_value=mock_strategy)

        test = _make_test(["naive"])

        with patch(
            "app.services.orchestrator.get_strategy_registry",
            return_value=mock_registry,
        ):
            orchestrator = StrategyOrchestrator(mock_db, progress_callback=track_progress)
            await orchestrator.execute(test)

        assert "test.started" in progress_events
        assert "strategy.complete" in progress_events
        assert "test.complete" in progress_events

    @pytest.mark.asyncio
    async def test_progress_callback_error_ignored(self):
        """Progress callback errors don't fail execution."""
        mock_db = AsyncMock()

        async def bad_callback(event, test_id, data=None):
            raise RuntimeError("Callback failed")

        mock_strategy = MagicMock()
        mock_strategy.execute_with_timeout = AsyncMock(
            return_value=_make_strategy_result()
        )

        mock_registry = MagicMock()
        mock_registry.create_strategy = MagicMock(return_value=mock_strategy)

        test = _make_test(["naive"])

        with patch(
            "app.services.orchestrator.get_strategy_registry",
            return_value=mock_registry,
        ):
            orchestrator = StrategyOrchestrator(mock_db, progress_callback=bad_callback)
            result = await orchestrator.execute(test)

        # Should complete despite callback failure
        assert result.status == TestStatus.COMPLETED
