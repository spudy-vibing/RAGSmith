"""Strategy schemas."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class StrategyParameter(BaseModel):
    """Schema for a strategy parameter definition."""

    name: str
    type: str  # int, float, str, bool
    default: Any
    description: str
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    options: Optional[list[str]] = None  # For enum-like params


class StrategyConfig(BaseModel):
    """Schema for strategy configuration."""

    strategy_name: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class StrategyInfo(BaseModel):
    """Schema for strategy information."""

    name: str
    display_name: str
    description: str
    category: str  # basic, hybrid, hierarchical, self-corrective, agentic
    parameters: list[StrategyParameter]
    requires_neo4j: bool = False
    estimated_cost_multiplier: float = 1.0  # HyDE = 2x, Agentic = 2-5x


class StrategyListResponse(BaseModel):
    """Schema for list of available strategies."""

    strategies: list[StrategyInfo]
    total: int
