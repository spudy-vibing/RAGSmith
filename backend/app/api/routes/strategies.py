"""Strategy management endpoints."""

from fastapi import APIRouter, HTTPException

from app.schemas.strategy import StrategyConfig, StrategyInfo, StrategyListResponse
from app.strategies.registry import get_strategy_registry

router = APIRouter(prefix="/strategies")


@router.get("", response_model=StrategyListResponse)
async def list_strategies():
    """List all available RAG strategies."""
    registry = get_strategy_registry()
    strategies = registry.list_strategies()

    return StrategyListResponse(
        strategies=strategies,
        total=len(strategies),
    )


@router.get("/{strategy_name}", response_model=StrategyInfo)
async def get_strategy(strategy_name: str):
    """Get details for a specific strategy."""
    registry = get_strategy_registry()
    strategy = registry.get_strategy_info(strategy_name)

    if not strategy:
        raise HTTPException(status_code=404, detail=f"Strategy '{strategy_name}' not found")

    return strategy


@router.get("/{strategy_name}/config", response_model=StrategyConfig)
async def get_strategy_config(strategy_name: str):
    """Get current configuration for a strategy."""
    registry = get_strategy_registry()

    if not registry.has_strategy(strategy_name):
        raise HTTPException(status_code=404, detail=f"Strategy '{strategy_name}' not found")

    config = registry.get_strategy_config(strategy_name)
    return config


@router.put("/{strategy_name}/config", response_model=StrategyConfig)
async def update_strategy_config(
    strategy_name: str,
    config: StrategyConfig,
):
    """Update configuration for a strategy."""
    registry = get_strategy_registry()

    if not registry.has_strategy(strategy_name):
        raise HTTPException(status_code=404, detail=f"Strategy '{strategy_name}' not found")

    # Validate and update config
    updated_config = registry.update_strategy_config(strategy_name, config.parameters)
    return updated_config
