"""Test, StrategyResult, and Evaluation models."""

import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TestStatus(str, enum.Enum):
    """Test execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TestType(str, enum.Enum):
    """Test types."""

    SINGLE = "single"
    BATCH = "batch"


class ResultStatus(str, enum.Enum):
    """Individual strategy result status."""

    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"


class Difficulty(str, enum.Enum):
    """Ground truth difficulty levels."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Test(Base):
    """Test execution record."""

    __tablename__ = "tests"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    test_type: Mapped[TestType] = mapped_column(
        Enum(TestType), nullable=False, default=TestType.SINGLE
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    strategies: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    configuration: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    status: Mapped[TestStatus] = mapped_column(
        Enum(TestStatus), nullable=False, default=TestStatus.PENDING, index=True
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    batch_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True
    )
    created_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    # Relationships
    results: Mapped[list["StrategyResult"]] = relationship(
        "StrategyResult", back_populates="test", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Test {self.id[:8]} {self.status.value}>"


class StrategyResult(Base):
    """Individual strategy execution result."""

    __tablename__ = "strategy_results"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    test_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("tests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    strategy_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retrieved_chunks: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )  # [{chunk_id, score, text}]
    metrics: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    execution_time: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    token_usage: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )  # {input, output, total}
    cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[ResultStatus] = mapped_column(
        Enum(ResultStatus), nullable=False, default=ResultStatus.SUCCESS
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    debug_info: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )  # Iteration details for Self-RAG, etc.
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    test: Mapped["Test"] = relationship("Test", back_populates="results")
    evaluation: Mapped[Optional["Evaluation"]] = relationship(
        "Evaluation", back_populates="strategy_result", uselist=False
    )

    def __repr__(self) -> str:
        return f"<StrategyResult {self.strategy_name} {self.status.value}>"


class GroundTruth(Base):
    """Ground truth for evaluation."""

    __tablename__ = "ground_truth"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    expected_answer: Mapped[str] = mapped_column(Text, nullable=False)
    source_documents: Mapped[Optional[list[str]]] = mapped_column(
        ARRAY(UUID(as_uuid=False)), nullable=True
    )
    difficulty: Mapped[Difficulty] = mapped_column(
        Enum(Difficulty), nullable=False, default=Difficulty.MEDIUM
    )
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    tags: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    def __repr__(self) -> str:
        return f"<GroundTruth {self.id[:8]} {self.difficulty.value}>"


class Evaluation(Base):
    """Evaluation metrics for a strategy result."""

    __tablename__ = "evaluations"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    strategy_result_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("strategy_results.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    ground_truth_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("ground_truth.id", ondelete="SET NULL"),
        nullable=True,
    )
    metrics: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )  # {faithfulness, relevancy, precision, recall, ...}
    is_correct: Mapped[Optional[bool]] = mapped_column(nullable=True)
    manual_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1-5
    evaluator_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    strategy_result: Mapped["StrategyResult"] = relationship(
        "StrategyResult", back_populates="evaluation"
    )

    def __repr__(self) -> str:
        return f"<Evaluation {self.id[:8]}>"
