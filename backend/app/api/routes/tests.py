"""Test execution endpoints."""

import asyncio
import csv
import io
import logging
from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, case, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.websocket import get_progress_callback
from app.database import async_session_maker, get_db
from app.models.test import StrategyResult, Test, TestStatus, TestType
from app.schemas.test import (
    BatchTestRequest,
    BatchTestResponse,
    BatchTestSummary,
    RetrievedChunk,
    SingleTestRequest,
    StrategyResultResponse,
    TestListResponse,
    TestResponse,
)
from app.services.orchestrator import StrategyOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tests")


def _serialize_results(test: Test) -> list[StrategyResultResponse]:
    """Convert DB StrategyResult objects to response schemas."""
    results = []
    for r in test.results:
        # retrieved_chunks is stored as {"chunks": [...]} in JSONB
        chunks = None
        if r.retrieved_chunks and isinstance(r.retrieved_chunks, dict):
            raw_chunks = r.retrieved_chunks.get("chunks", [])
            chunks = [RetrievedChunk(**c) for c in raw_chunks]
        elif r.retrieved_chunks and isinstance(r.retrieved_chunks, list):
            chunks = [RetrievedChunk(**c) for c in r.retrieved_chunks]

        results.append(
            StrategyResultResponse(
                id=r.id,
                strategy_name=r.strategy_name,
                answer=r.answer,
                retrieved_chunks=chunks,
                metrics=r.metrics,
                execution_time=r.execution_time,
                token_usage=r.token_usage,
                cost=r.cost,
                status=r.status,
                error_message=r.error_message,
                debug_info=r.debug_info,
                created_at=r.created_at,
            )
        )
    return results


def _build_test_response(test: Test, results: list[StrategyResultResponse]) -> TestResponse:
    """Build a TestResponse from a Test model."""
    return TestResponse(
        id=test.id,
        test_type=test.test_type,
        query=test.query,
        strategies=test.strategies,
        configuration=test.configuration,
        batch_id=test.batch_id,
        status=test.status,
        started_at=test.started_at,
        completed_at=test.completed_at,
        results=results,
        created_at=test.created_at,
    )


async def _run_test_background(test_id: str, query: str, strategies: list[str], configuration: Optional[dict]) -> None:
    """Run test execution in the background with its own DB session."""
    async with async_session_maker() as db:
        try:
            # Re-fetch the test in this session
            result = await db.execute(
                select(Test).where(Test.id == test_id)
            )
            test = result.scalar_one_or_none()
            if not test:
                logger.error(f"Background task: test {test_id} not found")
                return

            progress_callback = get_progress_callback(test.id)
            orchestrator = StrategyOrchestrator(db, progress_callback=progress_callback)
            await orchestrator.execute(test)
        except Exception as e:
            logger.error(f"Background task failed for test {test_id}: {e}")
            try:
                test.status = TestStatus.FAILED
                await db.commit()
                # Notify via WebSocket
                callback = get_progress_callback(test_id)
                await callback("test.error", test_id, {"status": str(e)})
            except Exception:
                pass


async def _run_batch_background(batch_id: str, test_ids: list[str], strategies: list[str], configuration: Optional[dict]) -> None:
    """Run batch test execution sequentially (one query at a time to avoid overloading Ollama)."""
    async with async_session_maker() as db:
        completed = 0
        total = len(test_ids)

        for test_id in test_ids:
            try:
                result = await db.execute(
                    select(Test).where(Test.id == test_id)
                )
                test = result.scalar_one_or_none()
                if not test:
                    logger.error(f"Batch: test {test_id} not found")
                    continue

                # Create a progress callback that also emits batch-level progress
                base_callback = get_progress_callback(test.id)

                # Use default args to capture current values (avoid late-binding closure bug)
                def _make_batch_cb(base_cb, b_id, comp, tot, query_text):
                    async def batch_progress_callback(event: str, tid: str, data: dict) -> None:
                        await base_cb(event, tid, data)
                        if event == "test.complete":
                            batch_cb = get_progress_callback(b_id)
                            await batch_cb("batch.query_complete", b_id, {
                                "completed": comp + 1,
                                "total": tot,
                                "test_id": tid,
                                "query": query_text,
                            })
                    return batch_progress_callback

                cb = _make_batch_cb(base_callback, batch_id, completed, total, test.query)
                orchestrator = StrategyOrchestrator(db, progress_callback=cb)
                await orchestrator.execute(test)
                completed += 1

            except Exception as e:
                logger.error(f"Batch: test {test_id} failed: {e}")
                try:
                    result = await db.execute(
                        select(Test).where(Test.id == test_id)
                    )
                    test = result.scalar_one_or_none()
                    if test:
                        test.status = TestStatus.FAILED
                        await db.commit()
                except Exception:
                    pass
                completed += 1

        # Emit batch complete
        try:
            batch_callback = get_progress_callback(batch_id)
            await batch_callback("batch.complete", batch_id, {
                "completed": completed,
                "total": total,
            })
        except Exception:
            pass


@router.post("/single", response_model=TestResponse)
async def run_single_test(
    request: SingleTestRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run a single query test across selected strategies.

    Creates the test record and returns immediately with status=pending.
    Execution runs in the background; subscribe via WebSocket for progress.
    """
    # Create test record
    test = Test(
        test_type=TestType.SINGLE,
        query=request.query,
        strategies=request.strategies,
        configuration=request.configuration,
        status=TestStatus.PENDING,
    )
    db.add(test)
    await db.commit()
    await db.refresh(test)

    # Launch execution in background
    asyncio.create_task(
        _run_test_background(test.id, test.query, test.strategies, test.configuration)
    )

    return _build_test_response(test, [])


@router.post("/batch", response_model=BatchTestSummary)
async def run_batch_test(
    request: BatchTestRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run a batch of queries across selected strategies.

    Creates one Test record per query, returns immediately with batch summary.
    Queries execute sequentially in background to avoid overloading Ollama.
    """
    batch_id = str(uuid4())
    test_ids = []

    for query_text in request.queries:
        query_text = query_text.strip()
        if not query_text:
            continue

        test = Test(
            test_type=TestType.BATCH,
            query=query_text,
            strategies=request.strategies,
            configuration=request.configuration,
            status=TestStatus.PENDING,
            batch_id=batch_id,
        )
        db.add(test)
        await db.flush()
        test_ids.append(test.id)

    await db.commit()

    if not test_ids:
        raise HTTPException(status_code=400, detail="No valid queries provided")

    # Launch batch execution in background
    asyncio.create_task(
        _run_batch_background(batch_id, test_ids, request.strategies, request.configuration)
    )

    return BatchTestSummary(
        batch_id=batch_id,
        total_queries=len(test_ids),
        strategies=request.strategies,
        test_ids=test_ids,
        status="pending",
    )


@router.get("/batch/{batch_id}", response_model=BatchTestResponse)
async def get_batch(
    batch_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get all tests in a batch."""
    query = (
        select(Test)
        .where(Test.batch_id == batch_id)
        .options(selectinload(Test.results))
        .order_by(Test.created_at)
    )
    result = await db.execute(query)
    tests = result.scalars().all()

    if not tests:
        raise HTTPException(status_code=404, detail="Batch not found")

    completed = sum(1 for t in tests if t.status == TestStatus.COMPLETED)
    failed = sum(1 for t in tests if t.status == TestStatus.FAILED)

    return BatchTestResponse(
        batch_id=batch_id,
        total_queries=len(tests),
        completed=completed,
        failed=failed,
        strategies=tests[0].strategies if tests else [],
        tests=[_build_test_response(t, _serialize_results(t)) for t in tests],
    )


@router.get("/stats/summary")
async def get_stats_summary(db: AsyncSession = Depends(get_db)):
    """Get dashboard summary statistics from real data."""
    from app.models.document import Document

    # Document count
    doc_count = await db.scalar(select(func.count()).select_from(Document)) or 0

    # Distinct companies
    companies_count = await db.scalar(
        select(func.count(func.distinct(Document.ticker)))
    ) or 0

    # Tests run
    tests_count = await db.scalar(select(func.count()).select_from(Test)) or 0

    # Available strategies (distinct strategy names that have been used)
    strategies_count = await db.scalar(
        select(func.count(func.distinct(StrategyResult.strategy_name)))
    ) or 0

    # Average latency (from successful results)
    avg_latency = await db.scalar(
        select(func.avg(StrategyResult.execution_time)).where(
            StrategyResult.status == "success",
            StrategyResult.execution_time.isnot(None),
        )
    )

    return {
        "documents": doc_count,
        "companies": companies_count,
        "tests_run": tests_count,
        "strategies": max(strategies_count, 12),  # At least show configured count
        "avg_latency": round(avg_latency, 2) if avg_latency else None,
    }


@router.get("/stats/analytics")
async def get_analytics(db: AsyncSession = Depends(get_db)):
    """Get analytics data for dashboard charts."""

    # 1. Strategy performance: avg execution_time, avg faithfulness, avg relevancy per strategy
    strategy_stats_query = (
        select(
            StrategyResult.strategy_name,
            func.avg(StrategyResult.execution_time).label("avg_latency"),
            func.count(StrategyResult.id).label("total_runs"),
            func.sum(case((StrategyResult.status == "success", 1), else_=0)).label("success_count"),
        )
        .group_by(StrategyResult.strategy_name)
        .order_by(StrategyResult.strategy_name)
    )
    result = await db.execute(strategy_stats_query)
    strategy_rows = result.all()

    strategy_performance = []
    for row in strategy_rows:
        # Get avg faithfulness and relevancy from metrics JSONB
        metrics_query = select(
            func.avg(StrategyResult.metrics["faithfulness"].as_float()).label("avg_faithfulness"),
            func.avg(StrategyResult.metrics["answer_relevancy"].as_float()).label("avg_relevancy"),
        ).where(
            StrategyResult.strategy_name == row.strategy_name,
            StrategyResult.metrics.isnot(None),
        )
        metrics_result = await db.execute(metrics_query)
        metrics_row = metrics_result.one()

        strategy_performance.append({
            "strategy": row.strategy_name,
            "avg_latency": round(float(row.avg_latency), 2) if row.avg_latency else 0,
            "avg_faithfulness": round(float(metrics_row.avg_faithfulness), 3) if metrics_row.avg_faithfulness else None,
            "avg_relevancy": round(float(metrics_row.avg_relevancy), 3) if metrics_row.avg_relevancy else None,
            "total_runs": row.total_runs,
            "success_rate": round(row.success_count / row.total_runs * 100, 1) if row.total_runs else 0,
        })

    # 2. Test history: tests per day (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    history_query = (
        select(
            cast(Test.created_at, Date).label("date"),
            func.count(Test.id).label("count"),
        )
        .where(Test.created_at >= thirty_days_ago)
        .group_by(cast(Test.created_at, Date))
        .order_by(cast(Test.created_at, Date))
    )
    result = await db.execute(history_query)
    history_rows = result.all()

    test_history = [
        {"date": row.date.isoformat(), "count": row.count}
        for row in history_rows
    ]

    return {
        "strategy_performance": strategy_performance,
        "test_history": test_history,
    }


@router.get("", response_model=TestListResponse)
async def list_tests(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[TestStatus] = None,
    db: AsyncSession = Depends(get_db),
):
    """List tests with optional filtering."""
    query = select(Test)

    if status:
        query = query.where(Test.status == status)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Add pagination and ordering
    query = query.order_by(Test.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    query = query.options(selectinload(Test.results))

    # Execute
    result = await db.execute(query)
    tests = result.scalars().all()

    items = [_build_test_response(t, _serialize_results(t)) for t in tests]

    pages = (total + page_size - 1) // page_size

    return TestListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{test_id}", response_model=TestResponse)
async def get_test(
    test_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific test by ID with results."""
    query = (
        select(Test)
        .where(Test.id == test_id)
        .options(selectinload(Test.results))
    )
    result = await db.execute(query)
    test = result.scalar_one_or_none()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    return _build_test_response(test, _serialize_results(test))


@router.get("/{test_id}/export")
async def export_test(
    test_id: str,
    format: str = Query("json", regex="^(json|csv)$"),
    db: AsyncSession = Depends(get_db),
):
    """Export test results as JSON or CSV."""
    query = (
        select(Test)
        .where(Test.id == test_id)
        .options(selectinload(Test.results))
    )
    result = await db.execute(query)
    test = result.scalar_one_or_none()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    if format == "json":
        response_data = _build_test_response(test, _serialize_results(test))
        return response_data

    # CSV format
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "strategy", "status", "answer_snippet", "execution_time",
        "faithfulness", "relevancy", "chunks_retrieved", "error",
    ])

    for r in test.results:
        faithfulness = None
        relevancy = None
        if r.metrics:
            faithfulness = r.metrics.get("faithfulness")
            relevancy = r.metrics.get("answer_relevancy")

        chunk_count = 0
        if r.retrieved_chunks:
            if isinstance(r.retrieved_chunks, dict):
                chunk_count = len(r.retrieved_chunks.get("chunks", []))
            elif isinstance(r.retrieved_chunks, list):
                chunk_count = len(r.retrieved_chunks)

        answer_snippet = (r.answer[:200] + "...") if r.answer and len(r.answer) > 200 else r.answer

        writer.writerow([
            r.strategy_name,
            r.status.value if hasattr(r.status, "value") else r.status,
            answer_snippet,
            round(r.execution_time, 2) if r.execution_time else "",
            round(faithfulness, 3) if faithfulness is not None else "",
            round(relevancy, 3) if relevancy is not None else "",
            chunk_count,
            r.error_message or "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=test_{test_id[:8]}.csv"},
    )


@router.delete("/{test_id}")
async def delete_test(
    test_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a test and its results."""
    query = select(Test).where(Test.id == test_id)
    result = await db.execute(query)
    test = result.scalar_one_or_none()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    await db.delete(test)
    await db.commit()

    return {"status": "deleted", "id": test_id}
