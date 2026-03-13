"""Strategy orchestrator for parallel execution."""

import asyncio
from datetime import datetime
from typing import Any, Callable, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.test import ResultStatus, StrategyResult, Test, TestStatus
from app.services.evaluation import EvaluationService
from app.services.llm import LLMService
from app.strategies.registry import get_strategy_registry

settings = get_settings()


# Type for progress callback
ProgressCallback = Callable[[str, str, Optional[dict]], Any]


class StrategyOrchestrator:
    """Orchestrates parallel execution of RAG strategies."""

    def __init__(
        self,
        db: AsyncSession,
        progress_callback: Optional[ProgressCallback] = None,
    ):
        self.db = db
        self.registry = get_strategy_registry()
        self.progress_callback = progress_callback
        self._eval_service = EvaluationService(llm_service=LLMService())

    async def _emit_progress(
        self, event: str, test_id: str, data: Optional[dict] = None
    ) -> None:
        """Emit progress event if callback is registered."""
        if self.progress_callback:
            try:
                result = self.progress_callback(event, test_id, data)
                if asyncio.iscoroutine(result):
                    await result
            except Exception:
                pass  # Don't fail execution on progress errors

    async def execute(
        self,
        test: Test,
        timeout: Optional[int] = None,
    ) -> Test:
        """
        Execute all strategies for a test in parallel.

        Args:
            test: Test record with query and selected strategies
            timeout: Optional timeout per strategy

        Returns:
            Updated test record with results
        """
        timeout = timeout or settings.strategy_timeout

        # Mark test as running
        test.status = TestStatus.RUNNING
        test.started_at = datetime.utcnow()
        await self.db.commit()

        # Emit test started event
        await self._emit_progress(
            "test.started",
            test.id,
            {
                "query": test.query,
                "strategies": test.strategies,
                "total": len(test.strategies),
            },
        )

        # Create tasks for each strategy
        tasks = []
        for strategy_name in test.strategies:
            task = self._execute_strategy(
                test_id=test.id,
                strategy_name=strategy_name,
                query=test.query,
                config=test.configuration,
                timeout=timeout,
            )
            tasks.append(task)

        # Execute all strategies in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        completed_count = 0
        for strategy_name, result in zip(test.strategies, results):
            if isinstance(result, Exception):
                # Strategy failed
                strategy_result = StrategyResult(
                    test_id=test.id,
                    strategy_name=strategy_name,
                    status=ResultStatus.ERROR,
                    error_message=str(result),
                )
            else:
                strategy_result = result

            self.db.add(strategy_result)
            completed_count += 1

            # Emit strategy complete event
            await self._emit_progress(
                "strategy.complete",
                test.id,
                {
                    "strategy_name": strategy_name,
                    "status": strategy_result.status.value,
                    "completed": completed_count,
                    "total": len(test.strategies),
                    "execution_time": strategy_result.execution_time,
                },
            )

        # Mark test as completed
        test.status = TestStatus.COMPLETED
        test.completed_at = datetime.utcnow()
        await self.db.commit()

        # Emit test complete event
        await self._emit_progress(
            "test.complete",
            test.id,
            {
                "status": "completed",
                "total_time": (
                    test.completed_at - test.started_at
                ).total_seconds(),
            },
        )

        return test

    async def _execute_strategy(
        self,
        test_id: str,
        strategy_name: str,
        query: str,
        config: Optional[dict],
        timeout: int,
    ) -> StrategyResult:
        """Execute a single strategy with timeout."""
        # Get strategy-specific config if provided
        strategy_config = None
        if config and strategy_name in config:
            strategy_config = config[strategy_name]

        # Create strategy instance
        strategy = self.registry.create_strategy(strategy_name, strategy_config)
        if not strategy:
            return StrategyResult(
                test_id=test_id,
                strategy_name=strategy_name,
                status=ResultStatus.ERROR,
                error_message=f"Strategy '{strategy_name}' not found",
            )

        try:
            # Execute with timeout
            result = await strategy.execute_with_timeout(query, timeout)

            # Run evaluation metrics (faithfulness + answer_relevancy)
            metrics = dict(result.metrics) if result.metrics else {}
            if result.answer and result.retrieved_chunks:
                try:
                    context_texts = [c.text for c in result.retrieved_chunks]
                    eval_metrics = await self._eval_service.evaluate_result(
                        query=query,
                        answer=result.answer,
                        context_chunks=context_texts,
                    )
                    metrics.update(eval_metrics)
                except Exception:
                    pass  # Don't fail the result if evaluation fails

            return StrategyResult(
                test_id=test_id,
                strategy_name=strategy_name,
                answer=result.answer,
                retrieved_chunks={
                    "chunks": [
                        {
                            "chunk_id": c.chunk_id,
                            "text": c.text,
                            "score": c.score,
                            "document_id": c.document_id,
                            "section": c.section,
                            "metadata": c.metadata,
                        }
                        for c in result.retrieved_chunks
                    ]
                },
                metrics=metrics,
                execution_time=result.execution_time,
                token_usage=result.token_usage,
                cost=result.cost,
                status=ResultStatus.SUCCESS,
                debug_info=result.debug_info,
            )

        except TimeoutError:
            return StrategyResult(
                test_id=test_id,
                strategy_name=strategy_name,
                status=ResultStatus.TIMEOUT,
                error_message=f"Strategy timed out after {timeout}s",
            )

        except Exception as e:
            return StrategyResult(
                test_id=test_id,
                strategy_name=strategy_name,
                status=ResultStatus.ERROR,
                error_message=str(e),
            )
