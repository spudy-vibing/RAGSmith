"""Base class for RAG strategies."""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from app.config import get_settings

settings = get_settings()


@dataclass
class RetrievalResult:
    """Result from retrieval step."""

    chunk_id: str
    text: str
    score: float
    document_id: Optional[str] = None
    section: Optional[str] = None
    metadata: Optional[dict] = None


@dataclass
class StrategyResult:
    """Complete result from strategy execution."""

    answer: str
    retrieved_chunks: list[RetrievalResult]
    execution_time: float
    token_usage: dict[str, int]  # {input, output, total}
    cost: float
    metrics: dict[str, Any] = field(default_factory=dict)
    debug_info: Optional[dict] = None  # For iterations, decisions, etc.


class BaseRAGStrategy(ABC):
    """
    Abstract base class for all RAG strategies.

    Each strategy implements:
    - retrieve(): Get relevant chunks for a query
    - generate(): Generate answer from query and context
    - execute(): Orchestrate the full pipeline (can be overridden)
    """

    name: str = "base"
    display_name: str = "Base Strategy"
    description: str = "Abstract base strategy"
    category: str = "base"
    requires_neo4j: bool = False
    cost_multiplier: float = 1.0

    def __init__(self, config: Optional[dict] = None):
        """Initialize strategy with optional config overrides."""
        self.config = self.default_config()
        if config:
            self.config.update(config)

    @classmethod
    def default_config(cls) -> dict:
        """Return default configuration for this strategy."""
        return {
            "top_k": settings.default_top_k,
            "embedding_model": settings.embedding_model,
            "llm_model": settings.ollama_chat_model if settings.llm_provider == "ollama" else settings.openai_chat_model,
            "temperature": 0.1,
            "max_tokens": 500,
        }

    @classmethod
    def parameter_definitions(cls) -> list[dict]:
        """Return parameter definitions for UI/API."""
        return [
            {
                "name": "top_k",
                "type": "int",
                "default": 5,
                "description": "Number of chunks to retrieve",
                "min_value": 1,
                "max_value": 20,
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

    @abstractmethod
    async def retrieve(self, query: str) -> list[RetrievalResult]:
        """
        Retrieve relevant chunks for the query.

        Args:
            query: The user's question

        Returns:
            List of RetrievalResult with chunks and scores
        """
        pass

    @abstractmethod
    async def generate(
        self, query: str, context: list[RetrievalResult]
    ) -> tuple[str, dict[str, int]]:
        """
        Generate answer from query and retrieved context.

        Args:
            query: The user's question
            context: Retrieved chunks from retrieve()

        Returns:
            Tuple of (answer_text, token_usage_dict)
        """
        pass

    async def execute(self, query: str) -> StrategyResult:
        """
        Execute the full RAG pipeline.

        Can be overridden by strategies that need custom orchestration
        (e.g., Self-RAG with iterations, Agentic with planning).

        Args:
            query: The user's question

        Returns:
            StrategyResult with answer, chunks, metrics, etc.
        """
        start_time = time.time()

        # Retrieve
        retrieved_chunks = await self.retrieve(query)

        # Generate
        answer, token_usage = await self.generate(query, retrieved_chunks)

        execution_time = time.time() - start_time

        # Calculate cost (simplified)
        cost = self._calculate_cost(token_usage)

        return StrategyResult(
            answer=answer,
            retrieved_chunks=retrieved_chunks,
            execution_time=execution_time,
            token_usage=token_usage,
            cost=cost,
            metrics={},
        )

    def _calculate_cost(self, token_usage: dict[str, int]) -> float:
        """Calculate approximate cost based on token usage."""
        # Simplified pricing (GPT-4 Turbo approximate)
        input_cost_per_1k = 0.01
        output_cost_per_1k = 0.03

        input_cost = (token_usage.get("input", 0) / 1000) * input_cost_per_1k
        output_cost = (token_usage.get("output", 0) / 1000) * output_cost_per_1k

        return (input_cost + output_cost) * self.cost_multiplier

    async def execute_with_timeout(
        self, query: str, timeout: int = None
    ) -> StrategyResult:
        """Execute with timeout protection."""
        timeout = timeout or settings.strategy_timeout
        try:
            return await asyncio.wait_for(self.execute(query), timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"Strategy {self.name} timed out after {timeout}s")
