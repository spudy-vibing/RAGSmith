# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

RAG Lab is a testing and evaluation platform for comparing RAG (Retrieval-Augmented Generation) strategies on SEC filings data. It enables side-by-side comparison of 12+ RAG implementations with comprehensive metrics collection.

**Primary use case:** Selecting optimal RAG strategies for Sentinel, a multi-agent AI system for portfolio monitoring using SEC filings (10-K, 10-Q, 8-K).

## Commands

### Backend (FastAPI)
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000  # Development server
pytest -v --cov=app                                   # Run tests with coverage
pytest tests/test_strategies.py::test_naive_rag -v   # Single test
black . && isort .                                    # Format code
alembic upgrade head                                  # Run migrations
alembic revision --autogenerate -m "description"     # Create migration
```

### Frontend (React + Vite)
```bash
cd frontend
npm run dev          # Development server (port 3000)
npm run build        # Production build
npm run lint         # ESLint
npm run format       # Prettier
npm test             # Jest tests
```

### Docker
```bash
docker-compose up -d              # Start all services
docker-compose logs -f backend    # Follow backend logs
docker-compose down               # Stop services
```

## Architecture

```
Frontend (React/TypeScript/Vite)
    ↓ REST API + WebSocket
Backend (FastAPI/Python 3.10+)
    ├── Strategy Orchestrator (parallel execution)
    ├── RAG Strategies (12 implementations)
    └── Evaluation Engine
    ↓
Data Layer
    ├── Qdrant (vectors/embeddings)
    ├── PostgreSQL (metadata, test results)
    ├── Redis (cache, task queue via Celery)
    └── Neo4j (optional, for GraphRAG)
```

### RAG Strategy Pattern

All strategies implement `BaseRAGStrategy`:

```python
class BaseRAGStrategy(ABC):
    async def retrieve(self, query: str) -> List[RetrievalResult]: ...
    async def generate(self, query: str, context: List[RetrievalResult]) -> str: ...
    async def execute(self, query: str) -> StrategyResult:
        # Orchestrates retrieve → generate → evaluate
```

Strategies are registered in `app/strategies/registry.py` and instantiated via factory function.

### Key Data Flows

1. **Single Query Test:** POST /api/tests/single → Strategy Orchestrator executes selected strategies in parallel → Results collected with metrics → WebSocket progress updates

2. **Batch Testing:** POST /api/tests/batch → Celery task queued → Progress via WebSocket → Results aggregated

3. **Document Ingestion:** Raw SEC filings → Chunking (4 strategies) → Embedding generation → Qdrant storage + PostgreSQL metadata

## Key Technical Decisions

- **Hybrid Search Fusion:** Use Reciprocal Rank Fusion (RRF) over linear combination for robustness to score scale differences between BM25 and vector search
- **Async everywhere:** All I/O operations use async/await; use `asyncio.gather()` for parallel operations
- **State management:** Zustand for React global state, React Query for server state
- **Chunking stored separately:** Embeddings in Qdrant, metadata in PostgreSQL (never store vectors in PostgreSQL)

## Performance Targets

- Single query (6 strategies): <30 seconds
- Retrieval: <1 second
- LLM generation: <5 seconds
- Dashboard load: <2 seconds
- Batch test (100 queries): <15 minutes

## SEC Filing Context

- **10-K:** Annual report (~100-200 pages)
- **10-Q:** Quarterly report (~50-100 pages)
- **8-K:** Current events (~5-50 pages)
- **Key sections:** Item 1 (Business), Item 7 (MD&A), Item 8 (Financial Statements)
- **Rate limit:** SEC EDGAR allows 10 requests/second
