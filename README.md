# RAGSmith

A testing and evaluation platform for comparing RAG (Retrieval-Augmented Generation) strategies on SEC filings data. RAGSmith enables side-by-side comparison of multiple RAG implementations with comprehensive metrics collection, helping you select optimal strategies for production use.

Built to feed into **Sentinel** — a multi-agent AI system for portfolio monitoring using SEC filings (10-K, 10-Q, 8-K).

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![React](https://img.shields.io/badge/React-18-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.1.0-009688)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [RAG Strategies](#rag-strategies)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Evaluation Metrics](#evaluation-metrics)
- [Project Structure](#project-structure)
- [Development](#development)
- [Performance Targets](#performance-targets)

---

## Features

- **12 RAG Strategies** — From naive vector search to agentic multi-step retrieval (6 implemented, 6 planned)
- **Side-by-Side Comparison** — Run multiple strategies on the same query and compare results in real time
- **Batch Testing** — Submit multiple queries, run them across strategies, and export results as CSV/JSON
- **Live Progress** — WebSocket-powered real-time progress updates during test execution
- **Comprehensive Metrics** — Faithfulness, answer relevancy, precision, recall, MRR, NDCG, cost tracking
- **SEC Filing Ingestion** — Automated download and parsing of 10-K, 10-Q, and 8-K filings from SEC EDGAR
- **Multiple Chunking Strategies** — Fixed-size, semantic, section-based, and hierarchical chunking
- **Interactive Dashboard** — Strategy performance charts, test history, success rates
- **Learning Center** — In-depth articles explaining each RAG strategy with implementation details
- **Fully Local** — Runs entirely on Ollama (no API costs) with optional OpenAI/Anthropic support

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│              Frontend (React + TypeScript)       │
│         Vite | Zustand | React Query | Recharts │
│                    Port 3000                     │
└──────────────┬──────────────┬───────────────────┘
               │ REST API     │ WebSocket
┌──────────────▼──────────────▼───────────────────┐
│              Backend (FastAPI + Python)          │
│                    Port 8000                     │
│  ┌─────────────────────────────────────────┐    │
│  │        Strategy Orchestrator             │    │
│  │    (parallel execution via asyncio)      │    │
│  └─────┬───────┬───────┬───────┬───────────┘    │
│  ┌─────▼──┐┌───▼───┐┌──▼──┐┌──▼──────────┐     │
│  │ Naive  ││Hybrid ││Rerank││Multi-Query  │ ... │
│  └────────┘└───────┘└─────┘└─────────────┘     │
│  ┌─────────────────────────────────────────┐    │
│  │        Evaluation Engine                 │    │
│  │  (faithfulness, relevancy, cost)         │    │
│  └─────────────────────────────────────────┘    │
└──────┬──────────┬──────────┬──────────┬─────────┘
       │          │          │          │
  ┌────▼───┐ ┌───▼────┐ ┌───▼──┐ ┌────▼───┐
  │ Qdrant │ │Postgres│ │Redis │ │Neo4j   │
  │vectors │ │metadata│ │cache │ │(future)│
  └────────┘ └────────┘ └──────┘ └────────┘
```

---

## RAG Strategies

### Implemented (6)

| Strategy | Category | Description | Cost |
|----------|----------|-------------|------|
| **Naive** | Basic | Vector similarity search → top-K → LLM generation | 1.0x |
| **Hybrid Search** | Retrieval | BM25 + vector search → Reciprocal Rank Fusion (RRF) | 1.0x |
| **Semantic Chunking** | Retrieval | Vector top-20 → re-embed → cosine similarity grouping → merged context | 1.5x |
| **Reranking** | Retrieval | Vector top-20 → cross-encoder reranking (`ms-marco-MiniLM-L-6-v2`) → top-5 | 1.2x |
| **Multi-Query** | Retrieval | LLM generates query variations → parallel retrieval → RRF fusion | 2.0x |
| **Parent Document** | Retrieval | Search child chunks (128 tok) → expand to parent chunks (512 tok) | 1.0x |

### Planned (6)

| Strategy | Category | Description |
|----------|----------|-------------|
| **Graph RAG** | Hierarchical | Neo4j knowledge graph traversal via Cypher queries |
| **RAPTOR** | Hierarchical | Recursive tree of cluster summaries |
| **Self-RAG** | Self-Corrective | Reflection and re-query loop (max 3 iterations) |
| **Corrective RAG** | Self-Corrective | Assess retrieval quality → conditional web search fallback |
| **Agentic RAG** | Agentic | Multi-agent ReAct system with tool use |
| **Adaptive RAG (HyDE)** | Agentic | Hypothetical document embeddings for improved retrieval |

All strategies implement `BaseRAGStrategy` with `retrieve()`, `generate()`, and `execute()` methods. Strategies are registered in a factory registry and executed in parallel via `asyncio.gather()`.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, TypeScript, Vite 5, Tailwind CSS, Radix UI, Recharts, Zustand, React Query |
| **Backend** | FastAPI, Python 3.10+, SQLAlchemy (async), Pydantic, Alembic |
| **Vector DB** | Qdrant (cosine similarity) |
| **Relational DB** | PostgreSQL 15 (metadata, test results, chunk records) |
| **Cache/Queue** | Redis 7 (caching, Celery broker) |
| **Graph DB** | Neo4j 5 (optional, for Graph RAG) |
| **LLM** | Ollama (llama3.2), OpenAI (GPT-4 Turbo), Anthropic (Claude) |
| **Embeddings** | Ollama (nomic-embed-text, 768d), OpenAI (text-embedding-3-small/large) |
| **Reranker** | cross-encoder/ms-marco-MiniLM-L-6-v2 (sentence-transformers) |
| **SEC Parsing** | BeautifulSoup, spaCy, tiktoken |

---

## Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 20+**
- **Docker & Docker Compose** (for Qdrant, PostgreSQL, Redis)
- **Ollama** (for local LLM and embeddings — [install guide](https://ollama.ai))

### 1. Clone and Configure

```bash
git clone <repository-url>
cd RAGSmith
cp .env.example .env
# Edit .env with your configuration (defaults work for local development)
```

### 2. Install Dependencies

```bash
make install
# Or manually:
cd backend && pip install -r requirements.txt
cd ../frontend && npm install
```

### 3. Start Infrastructure

```bash
make docker-up
# Starts PostgreSQL, Qdrant, Redis, and Neo4j containers
```

### 4. Pull Ollama Models

```bash
ollama pull llama3.2          # Chat model
ollama pull nomic-embed-text  # Embedding model (768 dimensions)
```

### 5. Run Database Migrations

```bash
make db-upgrade
# Or: cd backend && alembic upgrade head
```

### 6. Download and Ingest SEC Filings

```bash
# Download filings from SEC EDGAR (20 S&P 500 companies)
make sec-download

# Ingest into Qdrant + PostgreSQL
cd backend && python scripts/ingest_filings.py

# (Optional) Create hierarchical chunks for Parent Document strategy
cd backend && python scripts/ingest_hierarchical.py
```

### 7. Start Development Servers

```bash
# Terminal 1: Backend
make dev-backend    # http://localhost:8000

# Terminal 2: Frontend
make dev-frontend   # http://localhost:3000
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Usage

### Single Query Test

1. Navigate to **Test** page
2. Enter a query about SEC filings (e.g., "What are Apple's main revenue segments?")
3. Select strategies to compare
4. Click **Run Test** — watch real-time progress via WebSocket
5. Review results: answers, retrieved chunks, metrics, execution time

### Side-by-Side Comparison

1. Navigate to **Compare** page
2. Select up to 6 strategies
3. Run a query and compare answers, faithfulness, relevancy, and latency side-by-side

### Batch Testing

1. Navigate to **Batch** page
2. Enter multiple queries (one per line)
3. Select strategies and run
4. Export results as CSV or JSON for further analysis

### Dashboard

View aggregated analytics: strategy performance charts, test history trends, and success rates.

### Learning Center

Browse in-depth articles explaining each RAG strategy — how it works, when to use it, trade-offs, and implementation details.

---

## API Reference

### Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Basic liveness check |
| GET | `/health/ready` | Readiness check (PostgreSQL, Qdrant, Redis) |

### Tests

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/tests/single` | Run a single query test (async, returns immediately) |
| POST | `/api/tests/batch` | Run batch test with multiple queries |
| GET | `/api/tests` | List tests (paginated, filterable by status) |
| GET | `/api/tests/{id}` | Get test details with full results |
| GET | `/api/tests/{id}/export?format=csv\|json` | Export test results |
| GET | `/api/tests/batch/{batch_id}` | Get all tests in a batch |
| GET | `/api/tests/stats/summary` | Dashboard summary statistics |
| GET | `/api/tests/stats/analytics` | Strategy performance and test history data |
| DELETE | `/api/tests/{id}` | Delete a test and its results |

### Strategies

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/strategies` | List all registered strategies |
| GET | `/api/strategies/{name}` | Get strategy details |
| GET | `/api/strategies/{name}/config` | Get strategy configuration |
| PUT | `/api/strategies/{name}/config` | Update strategy configuration |

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/documents` | List documents (paginated, filterable) |
| GET | `/api/documents/{id}` | Get document details |
| DELETE | `/api/documents/{id}` | Delete document and associated chunks |

### WebSocket

Connect to `ws://localhost:8000/ws/tests` for real-time progress updates.

```json
// Subscribe to a test
{"action": "subscribe", "test_id": "test-uuid"}

// Server events
{"event": "test.started", "data": {...}}
{"event": "strategy.complete", "data": {"strategy": "naive", "status": "success"}}
{"event": "test.complete", "data": {...}}
```

---

## Evaluation Metrics

### Retrieval Metrics

| Metric | Description |
|--------|-------------|
| Precision@K | Fraction of retrieved chunks that are relevant |
| Recall@K | Fraction of relevant chunks that were retrieved |
| MRR | Mean Reciprocal Rank of the first relevant result |
| NDCG@K | Normalized Discounted Cumulative Gain |
| Context Recall | How much relevant context was captured |
| Context Precision | How precise the retrieved context is |

### Generation Metrics

| Metric | Description | Target |
|--------|-------------|--------|
| Faithfulness | Is the answer grounded in the retrieved context? | > 0.7 |
| Answer Relevancy | Does the answer address the query? | > 0.85 |
| Hallucination Rate | Fraction of unsupported claims | < 5% |

### Composite Score

```
Score = 0.30 * accuracy + 0.25 * faithfulness + 0.20 * relevancy
      - 0.10 * latency_penalty - 0.15 * cost_penalty
```

---

## Project Structure

```
RAGSmith/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI application entry point
│   │   ├── config.py                # Pydantic settings (all env vars)
│   │   ├── database.py              # DB connections (PostgreSQL, Qdrant, Redis)
│   │   ├── models/
│   │   │   ├── document.py          # Document, Chunk models
│   │   │   └── test.py              # Test, StrategyResult, Evaluation models
│   │   ├── routes/
│   │   │   ├── documents.py         # /api/documents endpoints
│   │   │   ├── strategies.py        # /api/strategies endpoints
│   │   │   ├── tests.py             # /api/tests endpoints + WebSocket
│   │   │   └── health.py            # /health endpoints
│   │   ├── services/
│   │   │   ├── embedding.py         # EmbeddingService (Ollama/OpenAI)
│   │   │   ├── llm.py               # LLMService (Ollama/OpenAI/Anthropic)
│   │   │   ├── vector_store.py      # VectorStoreService (Qdrant operations)
│   │   │   ├── bm25.py              # BM25 index + Reciprocal Rank Fusion
│   │   │   ├── reranker.py          # Cross-encoder reranking service
│   │   │   ├── evaluation.py        # Retrieval + generation metrics
│   │   │   ├── orchestrator.py      # Parallel strategy execution
│   │   │   ├── ingestion.py         # Document ingestion pipeline
│   │   │   ├── chunking.py          # 4 chunking strategies
│   │   │   └── sec_parser.py        # SEC filing HTML/text parser
│   │   └── strategies/
│   │       ├── base.py              # BaseRAGStrategy (abstract)
│   │       ├── registry.py          # Strategy factory + registration
│   │       ├── naive.py             # Naive vector search
│   │       ├── hybrid.py            # BM25 + vector with RRF
│   │       ├── semantic_chunking.py # Similarity-based chunk grouping
│   │       ├── reranking.py         # Cross-encoder reranking
│   │       ├── multi_query.py       # Query variation + parallel retrieval
│   │       └── parent_document.py   # Child → parent chunk expansion
│   ├── scripts/
│   │   ├── download_sec_filings.py  # SEC EDGAR downloader
│   │   ├── ingest_filings.py        # Bulk ingestion script
│   │   └── ingest_hierarchical.py   # Hierarchical chunk ingestion
│   ├── tests/                       # pytest test suite
│   ├── alembic/                     # Database migrations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx                  # Routes and app shell
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx    # Analytics charts + stats
│   │   │   ├── TestPage.tsx         # Single query testing
│   │   │   ├── ComparePage.tsx      # Side-by-side comparison
│   │   │   ├── BatchPage.tsx        # Batch testing + export
│   │   │   ├── DataPage.tsx         # Document browser
│   │   │   └── LearnPage.tsx        # Strategy learning center
│   │   ├── components/
│   │   │   ├── Layout.tsx           # App shell with sidebar nav
│   │   │   ├── QueryInput.tsx       # Query input with suggestions
│   │   │   ├── StrategySelector.tsx # Strategy picker by category
│   │   │   ├── ResultCard.tsx       # Strategy result display
│   │   │   └── ComparisonGrid.tsx   # Side-by-side results grid
│   │   ├── stores/testStore.ts      # Zustand state management
│   │   ├── hooks/useTestProgress.ts # WebSocket hook
│   │   ├── lib/api.ts              # Axios API client
│   │   └── content/strategies/      # Markdown articles for Learn section
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml               # Infrastructure services
├── Makefile                         # Development task runner
├── CLAUDE.md                        # AI assistant instructions
└── docs/
    ├── BRD.md                       # Business Requirements Document
    └── IMPLEMENTATION_PLAN.md       # Phased implementation roadmap
```

---

## Development

### Available Make Commands

```bash
make help            # Show all available commands
make install         # Install backend + frontend dependencies
make docker-up       # Start infrastructure (Postgres, Qdrant, Redis, Neo4j)
make docker-down     # Stop infrastructure
make dev-backend     # Start backend dev server (port 8000)
make dev-frontend    # Start frontend dev server (port 3000)
make test            # Run all tests
make test-backend    # Run backend tests with coverage
make test-frontend   # Run frontend tests
make lint            # Run linters (ruff, mypy, eslint)
make format          # Format code (black, isort, prettier)
make db-upgrade      # Apply database migrations
make db-migrate      # Create new migration
make sec-download    # Download SEC filings from EDGAR
make clean           # Remove generated files and caches
```

### Running Tests

```bash
# All backend tests with coverage
cd backend && pytest -v --cov=app

# Single test
cd backend && pytest tests/test_strategies.py::test_naive_rag -v

# Frontend tests
cd frontend && npm test
```

### Code Formatting

```bash
# Backend
cd backend && black . && isort .

# Frontend
cd frontend && npm run format
```

---

## Performance Targets

| Operation | Target |
|-----------|--------|
| Single query (6 strategies, parallel) | < 30 seconds |
| Retrieval step | < 1 second |
| LLM generation | < 5 seconds |
| Dashboard load | < 2 seconds |
| Batch test (100 queries) | < 15 minutes |
| Concurrent users | 10 users / 50 req/s |

---

## SEC Filing Context

RAGSmith is designed for financial document analysis. It processes three types of SEC filings:

| Filing | Description | Typical Size |
|--------|-------------|-------------|
| **10-K** | Annual report | 100-200 pages |
| **10-Q** | Quarterly report | 50-100 pages |
| **8-K** | Current events | 5-50 pages |

**Key sections analyzed:** Item 1 (Business Description), Item 7 (MD&A), Item 8 (Financial Statements)

SEC EDGAR rate limit: 10 requests/second. The downloader respects this with built-in throttling.

---

## Environment Variables

See [`.env.example`](.env.example) for all configuration options. Key settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `EMBEDDING_PROVIDER` | `ollama` | Embedding provider (`ollama`, `openai`) |
| `LLM_PROVIDER` | `ollama` | LLM provider (`ollama`, `openai`, `anthropic`) |
| `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text` | Ollama embedding model (768d) |
| `OLLAMA_CHAT_MODEL` | `llama3.2` | Ollama chat model |
| `DEFAULT_TOP_K` | `5` | Default number of chunks to retrieve |
| `DEFAULT_CHUNK_SIZE` | `512` | Default chunk size in tokens |
| `STRATEGY_TIMEOUT` | `120` | Strategy execution timeout (seconds) |
| `RERANKER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder model for reranking |

---

## License

MIT
