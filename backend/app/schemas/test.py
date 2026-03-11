"""Test and result schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.test import Difficulty, ResultStatus, TestStatus, TestType


class RetrievedChunk(BaseModel):
    """Schema for a retrieved chunk in results."""

    chunk_id: str
    text: str
    score: float
    document_id: Optional[str] = None
    section: Optional[str] = None
    metadata: Optional[dict] = None


class TokenUsage(BaseModel):
    """Schema for token usage tracking."""

    input: int
    output: int
    total: int


class SingleTestRequest(BaseModel):
    """Schema for single query test request."""

    query: str = Field(..., min_length=1, max_length=2000)
    strategies: list[str] = Field(
        ..., min_length=1, max_length=6, description="Strategy names to execute"
    )
    configuration: Optional[dict] = Field(
        None, description="Strategy-specific configuration overrides"
    )


class BatchTestRequest(BaseModel):
    """Schema for batch test request."""

    queries: list[str] = Field(
        ..., min_length=1, max_length=100, description="List of queries to test"
    )
    strategies: list[str] = Field(
        ..., min_length=1, max_length=6, description="Strategy names to execute"
    )
    configuration: Optional[dict] = Field(
        None, description="Strategy-specific configuration overrides"
    )


class BatchTestSummary(BaseModel):
    """Schema for batch test summary response (returned immediately)."""

    batch_id: str
    total_queries: int
    strategies: list[str]
    test_ids: list[str]
    status: str = "pending"


class BatchTestResponse(BaseModel):
    """Schema for batch test results."""

    batch_id: str
    total_queries: int
    completed: int
    failed: int
    strategies: list[str]
    tests: list["TestResponse"] = []


class StrategyResultResponse(BaseModel):
    """Schema for individual strategy result."""

    id: str
    strategy_name: str
    answer: Optional[str] = None
    retrieved_chunks: Optional[list[RetrievedChunk]] = None
    metrics: Optional[dict] = None
    execution_time: Optional[float] = None
    token_usage: Optional[TokenUsage] = None
    cost: Optional[float] = None
    status: ResultStatus
    error_message: Optional[str] = None
    debug_info: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TestResponse(BaseModel):
    """Schema for test response."""

    id: str
    test_type: TestType
    query: str
    strategies: list[str]
    configuration: Optional[dict] = None
    batch_id: Optional[str] = None
    status: TestStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: list[StrategyResultResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class TestListResponse(BaseModel):
    """Schema for paginated test list."""

    items: list[TestResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ==================== Ground Truth Schemas ====================


class GroundTruthCreate(BaseModel):
    """Schema for creating ground truth."""

    question: str = Field(..., min_length=1, max_length=2000)
    expected_answer: str = Field(..., min_length=1)
    source_documents: Optional[list[str]] = Field(
        None, description="List of document IDs that contain the answer"
    )
    difficulty: Difficulty = Difficulty.MEDIUM
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[list[str]] = None
    notes: Optional[str] = None


class GroundTruthUpdate(BaseModel):
    """Schema for updating ground truth."""

    question: Optional[str] = Field(None, min_length=1, max_length=2000)
    expected_answer: Optional[str] = Field(None, min_length=1)
    source_documents: Optional[list[str]] = None
    difficulty: Optional[Difficulty] = None
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[list[str]] = None
    notes: Optional[str] = None


class GroundTruthResponse(BaseModel):
    """Schema for ground truth response."""

    id: str
    question: str
    expected_answer: str
    source_documents: Optional[list[str]] = None
    difficulty: Difficulty
    category: Optional[str] = None
    tags: Optional[list[str]] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GroundTruthListResponse(BaseModel):
    """Schema for paginated ground truth list."""

    items: list[GroundTruthResponse]
    total: int
    page: int
    page_size: int
    pages: int


class EvaluationResponse(BaseModel):
    """Schema for evaluation result."""

    id: str
    strategy_result_id: str
    ground_truth_id: Optional[str] = None
    metrics: Optional[dict] = None
    is_correct: Optional[bool] = None
    manual_score: Optional[int] = None
    evaluator_notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
