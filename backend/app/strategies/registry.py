"""Strategy registry for managing available RAG strategies."""

from functools import lru_cache
from typing import Optional, Type

from app.schemas.strategy import StrategyConfig, StrategyInfo, StrategyParameter
from app.strategies.base import BaseRAGStrategy


class StrategyRegistry:
    """Registry for managing RAG strategy classes and configurations."""

    def __init__(self):
        self._strategies: dict[str, Type[BaseRAGStrategy]] = {}
        self._configs: dict[str, dict] = {}

    def register(self, strategy_class: Type[BaseRAGStrategy]) -> None:
        """Register a strategy class."""
        self._strategies[strategy_class.name] = strategy_class
        self._configs[strategy_class.name] = strategy_class.default_config()

    def has_strategy(self, name: str) -> bool:
        """Check if a strategy is registered."""
        return name in self._strategies

    def get_strategy_class(self, name: str) -> Optional[Type[BaseRAGStrategy]]:
        """Get strategy class by name."""
        return self._strategies.get(name)

    def create_strategy(
        self, name: str, config: Optional[dict] = None
    ) -> Optional[BaseRAGStrategy]:
        """Create a strategy instance with optional config overrides."""
        strategy_class = self._strategies.get(name)
        if not strategy_class:
            return None

        # Merge default config with overrides
        merged_config = self._configs.get(name, {}).copy()
        if config:
            merged_config.update(config)

        return strategy_class(config=merged_config)

    def list_strategies(self) -> list[StrategyInfo]:
        """List all registered strategies with their info."""
        strategies = []
        for name, cls in self._strategies.items():
            params = [
                StrategyParameter(**p) for p in cls.parameter_definitions()
            ]
            strategies.append(
                StrategyInfo(
                    name=cls.name,
                    display_name=cls.display_name,
                    description=cls.description,
                    category=cls.category,
                    parameters=params,
                    requires_neo4j=cls.requires_neo4j,
                    estimated_cost_multiplier=cls.cost_multiplier,
                )
            )
        return strategies

    def get_strategy_info(self, name: str) -> Optional[StrategyInfo]:
        """Get info for a specific strategy."""
        cls = self._strategies.get(name)
        if not cls:
            return None

        params = [StrategyParameter(**p) for p in cls.parameter_definitions()]
        return StrategyInfo(
            name=cls.name,
            display_name=cls.display_name,
            description=cls.description,
            category=cls.category,
            parameters=params,
            requires_neo4j=cls.requires_neo4j,
            estimated_cost_multiplier=cls.cost_multiplier,
        )

    def get_strategy_config(self, name: str) -> StrategyConfig:
        """Get current config for a strategy."""
        return StrategyConfig(
            strategy_name=name,
            parameters=self._configs.get(name, {}),
        )

    def update_strategy_config(
        self, name: str, parameters: dict
    ) -> StrategyConfig:
        """Update configuration for a strategy."""
        if name in self._configs:
            self._configs[name].update(parameters)
        return self.get_strategy_config(name)


# Global registry instance
_registry: Optional[StrategyRegistry] = None


@lru_cache
def get_strategy_registry() -> StrategyRegistry:
    """Get the global strategy registry, initializing if needed."""
    global _registry
    if _registry is None:
        _registry = StrategyRegistry()
        _register_all_strategies(_registry)
    return _registry


def _register_all_strategies(registry: StrategyRegistry) -> None:
    """Register all available strategies."""
    # Import here to avoid circular imports
    from app.strategies.naive import NaiveRAGStrategy
    from app.strategies.hybrid import HybridSearchRAGStrategy
    from app.strategies.semantic_chunking import SemanticChunkingRAGStrategy
    from app.strategies.reranking import RerankingRAGStrategy
    from app.strategies.multi_query import MultiQueryRAGStrategy
    from app.strategies.parent_document import ParentDocumentRAGStrategy

    # Register strategies
    registry.register(NaiveRAGStrategy)
    registry.register(HybridSearchRAGStrategy)
    registry.register(SemanticChunkingRAGStrategy)
    registry.register(RerankingRAGStrategy)
    registry.register(MultiQueryRAGStrategy)
    registry.register(ParentDocumentRAGStrategy)
