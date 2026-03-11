# Business Requirements Document (BRD)
## RAG Strategy Testing & Visualization Platform

**Document Version:** 1.0  
**Date:** February 26, 2026  
**Author:** Technical Team  
**Status:** Draft for Review

---

## Executive Summary

### Purpose
This document outlines the technical and business requirements for a comprehensive RAG (Retrieval-Augmented Generation) Strategy Testing and Visualization Platform designed to evaluate, compare, and optimize different RAG implementations for SEC filings data.

### Business Objectives
1. Enable rapid testing and comparison of multiple RAG strategies side-by-side
2. Provide data-driven insights to select optimal RAG approach for production
3. Reduce time-to-production by identifying best-performing strategies early
4. Establish baseline metrics and continuous evaluation framework
5. Support iterative improvement of RAG systems through comprehensive analytics

### Success Criteria
- Ability to test 6+ different RAG strategies simultaneously
- Complete test cycle execution in <5 minutes for single query
- 95% accuracy in performance metric reporting
- Support for batch testing of 100+ queries
- Export capabilities for all test results and analytics
- Sub-2 second response time for UI interactions

### Target Users
- **Primary:** AI/ML Engineers building RAG systems
- **Secondary:** Data Scientists evaluating retrieval strategies
- **Tertiary:** Product Managers making technology decisions

---

## Table of Contents

1. [Project Scope](#1-project-scope)
2. [System Architecture](#2-system-architecture)
3. [Functional Requirements](#3-functional-requirements)
4. [Non-Functional Requirements](#4-non-functional-requirements)
5. [Data Requirements](#5-data-requirements)
6. [RAG Strategy Specifications](#6-rag-strategy-specifications)
7. [User Interface Requirements](#7-user-interface-requirements)
8. [API Specifications](#8-api-specifications)
9. [Evaluation Metrics](#9-evaluation-metrics)
10. [Integration Requirements](#10-integration-requirements)
11. [Security Requirements](#11-security-requirements)
12. [Performance Requirements](#12-performance-requirements)
13. [Testing Requirements](#13-testing-requirements)
14. [Deployment Requirements](#14-deployment-requirements)
15. [Timeline & Milestones](#15-timeline--milestones)
16. [Risks & Mitigation](#16-risks--mitigation)
17. [Appendices](#17-appendices)

---

## 1. Project Scope

### 1.1 In Scope

#### Core Features
- Multi-strategy RAG implementation and testing framework
- Interactive web-based UI for query testing and visualization
- Batch testing capability with ground truth validation
- Comprehensive metrics collection and analysis
- Side-by-side strategy comparison interface
- Real-time performance monitoring during test execution
- Export functionality for results and reports
- Configuration management for strategy parameters
- Historical test result storage and retrieval
- Analytics dashboard with visualizations

#### RAG Strategies to Implement
1. Naive/Baseline RAG
2. Hybrid Search RAG (BM25 + Vector)
3. Semantic Chunking RAG
4. Parent Document Retrieval
5. Self-RAG (with reflection)
6. Corrective RAG (CRAG)
7. RAPTOR (Hierarchical)
8. GraphRAG
9. Agentic RAG
10. Multi-Query RAG
11. Reranking RAG
12. HyDE (Hypothetical Document Embeddings)

#### Data Sources
- SEC EDGAR filings (10-K, 10-Q, 8-K)
- S&P 500 companies
- Last 5 years of filings (2020-2025)
- Initial test dataset: 20 companies, ~100-150 filings

### 1.2 Out of Scope

- Production deployment for end-users (this is a testing/evaluation tool)
- Real-time filing updates from SEC
- User authentication and multi-tenancy (single user/team deployment)
- Custom RAG strategy development UI (strategies are pre-defined)
- Training or fine-tuning of embedding models
- Financial analysis or investment recommendations

### 1.3 Assumptions

- Users have technical background in AI/ML
- Local or cloud infrastructure available (Docker-compatible)
- Access to LLM APIs (OpenAI, Anthropic, or local models)
- SEC filings data is pre-downloaded and stored locally
- Users understand RAG concepts and evaluation metrics
- Python 3.10+ environment available
- Sufficient compute resources for parallel strategy execution

### 1.4 Constraints

- Must respect OpenAI/Anthropic API rate limits
- SEC EDGAR rate limit: 10 requests/second
- Initial dataset limited to 20 companies for testing
- Browser compatibility: Chrome 90+, Firefox 88+, Safari 14+
- Maximum file upload size: 100MB
- Maximum concurrent tests: 5
- Storage limit: 50GB for test results and cache

---

## 2. System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React + TypeScript)            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Dashboard    │  │ Comparison   │  │ Analytics        │  │
│  │ View         │  │ View         │  │ Dashboard        │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API / WebSocket
┌────────────────────────┴────────────────────────────────────┐
│                   Backend (FastAPI + Python)                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ API Layer    │  │ Strategy     │  │ Evaluation       │  │
│  │              │  │ Orchestrator │  │ Engine           │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ RAG          │  │ Vector DB    │  │ Cache Layer      │  │
│  │ Strategies   │  │ Manager      │  │ (Redis)          │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────┴────────────────────────────────────┐
│                      Data Layer                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Vector DB    │  │ Metadata DB  │  │ Document Store   │  │
│  │ (Qdrant)     │  │ (PostgreSQL) │  │ (S3/Local FS)    │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Technology Stack

#### Frontend
- **Framework:** React 18+
- **Language:** TypeScript 5+
- **State Management:** Zustand or Redux Toolkit
- **Styling:** Tailwind CSS 3+
- **Charts:** Recharts
- **UI Components:** Radix UI / shadcn/ui
- **Build Tool:** Vite
- **Code Editor:** Monaco Editor (for viewing retrieved chunks)

#### Backend
- **Framework:** FastAPI 0.100+
- **Language:** Python 3.10+
- **Async Runtime:** asyncio + uvicorn
- **Task Queue:** Celery (for batch processing)
- **Message Broker:** Redis

#### Data Storage
- **Vector Database:** Qdrant 1.7+
- **Metadata Database:** PostgreSQL 15+
- **Cache:** Redis 7+
- **Object Storage:** MinIO (S3-compatible) or local filesystem

#### RAG & ML Libraries
- **LLM Integration:** LangChain 0.1+, OpenAI SDK, Anthropic SDK
- **Embeddings:** sentence-transformers, OpenAI embeddings
- **Retrieval:** 
  - FAISS (for certain strategies)
  - BM25 (rank-bm25 library)
  - Qdrant client
- **Document Processing:** 
  - BeautifulSoup4 (HTML parsing)
  - python-docx
  - PyPDF2
  - spaCy (NLP)
- **Graph Processing:** NetworkX, Neo4j (for GraphRAG)

#### DevOps
- **Containerization:** Docker + Docker Compose
- **Testing:** pytest, jest
- **CI/CD:** GitHub Actions
- **Monitoring:** Prometheus + Grafana (optional)

### 2.3 Component Descriptions

#### 2.3.1 Frontend Components

**Dashboard Component**
- Displays system overview and recent tests
- Quick query input for ad-hoc testing
- Navigation to other views

**Comparison Component**
- Multi-strategy selection interface
- Side-by-side results display
- Interactive parameter configuration
- Real-time execution status

**Analytics Component**
- Historical performance charts
- Strategy comparison visualizations
- Cost and latency analysis
- Export functionality

**Configuration Panel**
- Strategy-specific parameter tuning
- Global settings management
- LLM provider configuration

#### 2.3.2 Backend Components

**API Layer**
- RESTful endpoints for CRUD operations
- WebSocket for real-time updates
- Request validation and error handling
- Rate limiting

**Strategy Orchestrator**
- Manages parallel execution of strategies
- Handles timeouts and retries
- Collects results from all strategies
- Publishes progress updates via WebSocket

**RAG Strategy Implementations**
- Each strategy as a self-contained module
- Common interface for initialization and execution
- Strategy-specific configuration handling
- Logging and instrumentation

**Evaluation Engine**
- Computes evaluation metrics
- Compares results against ground truth
- Calculates faithfulness, relevancy, precision, recall
- Generates performance reports

**Vector DB Manager**
- Handles document ingestion and indexing
- Manages multiple collections (per strategy if needed)
- Executes similarity searches
- Handles batch operations

**Cache Layer**
- Caches LLM responses (optional)
- Caches expensive retrieval results
- TTL-based invalidation
- Cache hit/miss metrics

#### 2.3.3 Data Layer Components

**Vector Database (Qdrant)**
- Stores document embeddings
- Supports filtered searches (by company, date, filing type)
- Handles hybrid search (dense + sparse)
- Provides CRUD operations for vectors

**Metadata Database (PostgreSQL)**
- Stores filing metadata (company, CIK, date, type, URL)
- Stores test configurations and results
- Stores ground truth queries and answers
- User preferences and settings
- Audit logs

**Document Store**
- Raw filing HTML/text files
- Processed chunks
- Indexed by filing ID
- Supports retrieval by document ID

---

## 3. Functional Requirements

### 3.1 Data Management

#### FR-DM-001: Document Ingestion
**Priority:** P0 (Critical)
**Description:** System shall support bulk ingestion of SEC filings from local storage.

**Requirements:**
- Accept filings in HTML, TXT, and PDF formats
- Parse and extract clean text from filings
- Extract metadata (company name, ticker, CIK, filing type, date, sections)
- Support batch processing of 100+ documents
- Progress tracking during ingestion
- Error handling and retry mechanism
- Duplicate detection and handling
- Support for resumable ingestion (checkpoint/restart)

**Acceptance Criteria:**
- Successfully ingest 100 filings in <30 minutes
- 99.9% text extraction accuracy
- Proper metadata extraction for 100% of filings
- Graceful handling of malformed documents

#### FR-DM-002: Document Chunking
**Priority:** P0
**Description:** System shall support multiple chunking strategies for document processing.

**Chunking Strategies:**
1. **Fixed-size chunking** (by tokens)
   - Configurable chunk size (default: 512 tokens)
   - Configurable overlap (default: 50 tokens)
2. **Semantic chunking** (by meaning)
   - Break at sentence boundaries
   - Group semantically similar sentences
3. **Section-based chunking**
   - Extract and chunk by filing sections (Item 1, Item 7, etc.)
   - Preserve section headers as metadata
4. **Hierarchical chunking** (for RAPTOR)
   - Create parent-child chunk relationships
   - Support multiple levels of abstraction

**Acceptance Criteria:**
- Support all 4 chunking strategies
- Configurable parameters per strategy
- Preserve source document references
- Maintain chunk metadata (position, parent document, section)

#### FR-DM-003: Embedding Generation
**Priority:** P0
**Description:** System shall generate and store embeddings for all document chunks.

**Requirements:**
- Support multiple embedding models:
  - OpenAI text-embedding-3-small
  - OpenAI text-embedding-3-large
  - sentence-transformers (all-MiniLM-L6-v2, e5-base-v2)
  - Custom models via API
- Batch embedding generation for efficiency
- Store embeddings in vector database
- Support re-embedding with different models
- Cache embeddings to avoid regeneration

**Acceptance Criteria:**
- Embed 10,000 chunks in <10 minutes (OpenAI API)
- Embed 10,000 chunks in <5 minutes (local model)
- Support models with 384, 768, 1536, 3072 dimensions
- 100% successful storage in vector DB

#### FR-DM-004: Data Export
**Priority:** P1
**Description:** System shall support exporting processed data and test results.

**Export Formats:**
- CSV (for tabular data)
- JSON (for structured data)
- Markdown (for reports)
- PDF (for formatted reports)

**Exportable Data:**
- Test results (all metrics)
- Strategy comparison reports
- Retrieved chunks with metadata
- Cost and performance analytics
- Configuration snapshots

**Acceptance Criteria:**
- Export completes in <30 seconds for typical result set
- All formats maintain data integrity
- Exported files can be re-imported for analysis

### 3.2 RAG Strategy Execution

#### FR-RS-001: Strategy Configuration
**Priority:** P0
**Description:** System shall allow configuration of each RAG strategy's parameters.

**Configurable Parameters (by strategy):**

**Naive RAG:**
- Top-K (number of chunks to retrieve)
- Similarity threshold
- Embedding model
- Chunk size
- LLM model and temperature

**Hybrid Search RAG:**
- Vector search top-K
- BM25 top-K
- Fusion strategy (RRF, linear, weighted)
- BM25 parameters (b, k1)
- RRF rank constant

**Self-RAG:**
- Retrieval threshold
- Self-critique prompts
- Re-retrieval triggers
- Max iterations

**RAPTOR:**
- Clustering algorithm (k-means, hierarchical)
- Number of abstraction levels
- Cluster size parameters

**GraphRAG:**
- Entity extraction model
- Relationship types
- Graph traversal depth
- Query type (Cypher, natural language)

**Agentic RAG:**
- Agent architecture (ReAct, Plan-and-Execute)
- Tool selection strategy
- Max agent iterations
- Sub-agent configurations

**Acceptance Criteria:**
- All parameters accessible via UI and API
- Parameter validation and bounds checking
- Save/load configuration profiles
- Default configurations for each strategy

#### FR-RS-002: Parallel Strategy Execution
**Priority:** P0
**Description:** System shall execute multiple strategies in parallel for the same query.

**Requirements:**
- Support executing 2-6 strategies simultaneously
- Independent execution (no cross-strategy dependencies)
- Timeout handling (max 60 seconds per strategy)
- Progress reporting for each strategy
- Graceful degradation if one strategy fails
- Resource management to prevent overload

**Acceptance Criteria:**
- All selected strategies execute in parallel
- Total execution time ≈ slowest strategy + overhead (<10%)
- Failed strategies don't block others
- Clear status for each strategy during execution

#### FR-RS-003: Single Query Testing
**Priority:** P0
**Description:** System shall support testing a single query across selected strategies.

**Requirements:**
- Input: Natural language question
- Output: Answers from each strategy with metrics
- Display side-by-side comparison
- Highlight best performing strategy
- Show retrieved chunks for each strategy
- Display execution timeline

**Acceptance Criteria:**
- Query execution completes in <30 seconds (for 6 strategies)
- All results displayed in comparison view
- Metrics calculated for each strategy
- Retrieved chunks viewable on demand

#### FR-RS-004: Batch Query Testing
**Priority:** P1
**Description:** System shall support batch testing with multiple queries.

**Requirements:**
- Import queries from CSV/JSON
- Support ground truth answers for evaluation
- Execute all queries across all selected strategies
- Progress tracking (queries completed, time remaining)
- Pausable and resumable execution
- Aggregate statistics across all queries
- Export batch results

**Acceptance Criteria:**
- Successfully execute 100 queries across 6 strategies in <15 minutes
- Accurate progress reporting (±10% time estimate)
- Pause/resume functionality works without data loss
- Aggregated metrics match individual query metrics

#### FR-RS-005: Ground Truth Management
**Priority:** P1
**Description:** System shall support creating and managing ground truth queries.

**Requirements:**
- Create ground truth query with:
  - Question text
  - Expected answer
  - Source document(s)
  - Difficulty level (easy, medium, hard)
  - Category (revenue, growth, operations, etc.)
- Edit existing ground truth
- Delete ground truth
- Import/export ground truth sets
- Tag queries for organization

**Acceptance Criteria:**
- CRUD operations for ground truth queries
- Validation of ground truth format
- Support for 500+ ground truth queries
- Bulk import from CSV

### 3.3 Evaluation & Metrics

#### FR-EM-001: Automatic Evaluation
**Priority:** P0
**Description:** System shall automatically evaluate strategy performance using multiple metrics.

**Evaluation Metrics:**

**Retrieval Metrics:**
- Precision@K
- Recall@K
- MRR (Mean Reciprocal Rank)
- NDCG (Normalized Discounted Cumulative Gain)
- Context Precision
- Context Recall

**Generation Metrics:**
- Faithfulness (answer grounded in context)
- Answer Relevancy
- Hallucination detection
- Completeness

**Performance Metrics:**
- Latency (total time)
- Token usage (input + output)
- Cost (based on LLM pricing)
- Throughput (queries per minute)

**Acceptance Criteria:**
- All metrics calculated automatically
- Metric calculation completes in <5 seconds per query
- 95% accuracy in metric computation (validated against manual evaluation)
- Metrics stored with test results

#### FR-EM-002: Manual Evaluation Interface
**Priority:** P2
**Description:** System shall support manual evaluation and scoring of strategy outputs.

**Requirements:**
- Review generated answers
- Provide 1-5 star rating
- Mark as correct/incorrect
- Add evaluation notes
- Compare against ground truth
- Override automatic evaluation

**Acceptance Criteria:**
- Manual evaluation interface accessible for all test results
- Scores persist in database
- Manual scores override automatic scores in reports

#### FR-EM-003: Metric Visualization
**Priority:** P1
**Description:** System shall visualize metrics in charts and graphs.

**Chart Types:**
- Line charts (performance over time)
- Bar charts (strategy comparison)
- Scatter plots (latency vs accuracy)
- Heatmaps (metric correlation)
- Radar charts (multi-metric comparison)

**Acceptance Criteria:**
- All chart types implemented
- Interactive tooltips and legends
- Export charts as PNG/SVG
- Responsive design for different screen sizes

### 3.4 User Interface

#### FR-UI-001: Dashboard View
**Priority:** P0
**Description:** System shall provide a dashboard overview of the system state.

**Dashboard Elements:**
- Dataset overview (# documents, companies, date range, size)
- Recent test results (last 10)
- Quick query input
- Strategy performance summary
- System health indicators

**Acceptance Criteria:**
- Dashboard loads in <2 seconds
- All metrics updated in real-time
- Quick query functional from dashboard

#### FR-UI-002: Strategy Comparison View
**Priority:** P0
**Description:** System shall provide side-by-side comparison of strategy results.

**Features:**
- Strategy selection checkboxes
- Parameter configuration panel
- Run button with status indicator
- Side-by-side answer display
- Metric comparison table
- Best strategy highlighting
- Drill-down to detailed analysis

**Acceptance Criteria:**
- Support comparing 2-6 strategies
- Results update in real-time during execution
- UI remains responsive during long-running tests

#### FR-UI-003: Detailed Analysis View
**Priority:** P1
**Description:** System shall provide deep-dive analysis for individual strategy execution.

**Analysis Components:**
- Retrieved chunks with similarity scores
- Retrieval process visualization
- Reranking details (if applicable)
- LLM prompt used
- Token usage breakdown
- Execution timeline
- Evaluation metric breakdown

**Acceptance Criteria:**
- All analysis components accessible via drill-down
- Retrieved chunks displayed with highlighting
- Timeline shows each step with timestamps

#### FR-UI-004: Batch Testing View
**Priority:** P1
**Description:** System shall provide interface for batch testing operations.

**Features:**
- Query list management (add, edit, delete)
- Ground truth input
- Strategy selection
- Run controls (start, pause, stop)
- Progress bar with time estimate
- Live results table
- Export results button

**Acceptance Criteria:**
- Support 100+ queries in UI
- Progress updates every 2 seconds
- Pause/resume works without data loss

#### FR-UI-005: Analytics Dashboard
**Priority:** P1
**Description:** System shall provide analytics and visualizations across all tests.

**Analytics:**
- Performance trends over time
- Strategy win rates
- Cost analysis
- Latency distribution
- Accuracy distribution
- Query category performance

**Acceptance Criteria:**
- Charts render in <3 seconds
- Support filtering by date range, strategy, company
- Export analytics as PDF report

#### FR-UI-006: Configuration Panel
**Priority:** P1
**Description:** System shall provide UI for system and strategy configuration.

**Configuration Sections:**
- LLM provider settings (API keys, models)
- Vector database settings
- Strategy parameters
- Evaluation thresholds
- UI preferences
- Export preferences

**Acceptance Criteria:**
- All settings persisted to database
- Settings validation before save
- Reset to defaults option
- Import/export configuration

### 3.5 API Requirements

#### FR-API-001: RESTful API
**Priority:** P0
**Description:** System shall provide RESTful API for all major operations.

**API Endpoints:**

**Documents:**
- `POST /api/documents/ingest` - Ingest documents
- `GET /api/documents` - List documents with filters
- `GET /api/documents/{id}` - Get document details
- `DELETE /api/documents/{id}` - Delete document

**Strategies:**
- `GET /api/strategies` - List available strategies
- `GET /api/strategies/{id}/config` - Get strategy configuration
- `PUT /api/strategies/{id}/config` - Update strategy configuration

**Tests:**
- `POST /api/tests/single` - Run single query test
- `POST /api/tests/batch` - Start batch test
- `GET /api/tests/{id}` - Get test results
- `GET /api/tests` - List all tests
- `DELETE /api/tests/{id}` - Delete test

**Evaluation:**
- `POST /api/evaluation/calculate` - Calculate metrics
- `POST /api/evaluation/manual` - Submit manual evaluation

**Ground Truth:**
- `GET /api/groundtruth` - List ground truth queries
- `POST /api/groundtruth` - Create ground truth
- `PUT /api/groundtruth/{id}` - Update ground truth
- `DELETE /api/groundtruth/{id}` - Delete ground truth

**Analytics:**
- `GET /api/analytics/performance` - Performance analytics
- `GET /api/analytics/costs` - Cost analytics
- `GET /api/analytics/trends` - Trend data

**Export:**
- `POST /api/export/results` - Export test results
- `POST /api/export/report` - Generate PDF report

**Acceptance Criteria:**
- All endpoints return proper HTTP status codes
- Request/response validation
- Rate limiting (100 requests/minute)
- API documentation (OpenAPI/Swagger)
- Authentication support (API key)

#### FR-API-002: WebSocket Support
**Priority:** P1
**Description:** System shall provide WebSocket for real-time updates.

**WebSocket Events:**
- `test.started` - Test execution started
- `test.progress` - Progress update (% complete)
- `test.strategy.complete` - Individual strategy completed
- `test.complete` - All strategies completed
- `test.error` - Error occurred
- `batch.progress` - Batch test progress

**Acceptance Criteria:**
- WebSocket connection established in <1 second
- Updates pushed every 1-2 seconds during execution
- Graceful reconnection on disconnect

---

## 4. Non-Functional Requirements

### 4.1 Performance

#### NFR-P-001: Response Time
- Dashboard load time: <2 seconds
- Single query test (6 strategies): <30 seconds
- Batch test (100 queries, 6 strategies): <15 minutes
- API response time: <500ms (p95)
- UI interactions: <100ms

#### NFR-P-002: Throughput
- Support 10 concurrent users
- Handle 50 API requests/second
- Process 1000 documents/hour during ingestion

#### NFR-P-003: Scalability
- Support up to 100,000 documents
- Support up to 10,000 test results in database
- Vector database size: up to 50GB

### 4.2 Reliability

#### NFR-R-001: Availability
- System uptime: 99% (excluding maintenance)
- Graceful degradation if external services fail
- Auto-retry for transient failures

#### NFR-R-002: Data Integrity
- No data loss during crashes
- Atomic operations for test execution
- Database backups every 24 hours

### 4.3 Usability

#### NFR-U-001: User Experience
- Intuitive navigation (max 3 clicks to any feature)
- Consistent UI/UX patterns
- Responsive design (desktop, tablet)
- Error messages are clear and actionable
- Loading indicators for long operations

#### NFR-U-002: Accessibility
- Keyboard navigation support
- ARIA labels for screen readers
- Sufficient color contrast (WCAG 2.1 AA)
- Text scaling support

### 4.4 Maintainability

#### NFR-M-001: Code Quality
- 80% test coverage (backend)
- Type safety (TypeScript, Python type hints)
- Linting and formatting (ESLint, Black, isort)
- Code documentation (docstrings, JSDoc)

#### NFR-M-002: Logging and Monitoring
- Structured logging (JSON format)
- Log levels: DEBUG, INFO, WARNING, ERROR
- Request tracing (correlation IDs)
- Performance metrics collection
- Error tracking and alerting

### 4.5 Security

#### NFR-S-001: Authentication and Authorization
- API key authentication for API access
- Role-based access control (admin, user, viewer)
- Secure storage of API keys (encrypted)

#### NFR-S-002: Data Security
- HTTPS for all communications
- Environment variables for sensitive config
- No credentials in code or logs
- Input validation and sanitization

---

## 5. Data Requirements

### 5.1 Data Model

#### 5.1.1 Document Schema

```python
Document:
  - id: UUID (primary key)
  - company_name: string
  - ticker: string
  - cik: string (10 digits, zero-padded)
  - filing_type: enum (10-K, 10-Q, 8-K)
  - filing_date: date
  - period_of_report: date
  - accession_number: string
  - url: string (SEC EDGAR URL)
  - raw_text: text
  - processed_text: text
  - sections: jsonb
  - metadata: jsonb
  - file_size: integer (bytes)
  - created_at: timestamp
  - updated_at: timestamp
```

#### 5.1.2 Chunk Schema

```python
Chunk:
  - id: UUID (primary key)
  - document_id: UUID (foreign key)
  - chunk_index: integer
  - chunk_text: text
  - chunk_tokens: integer
  - embedding: vector (dimension varies by model)
  - chunk_type: enum (fixed, semantic, section, hierarchical)
  - section_name: string (nullable)
  - parent_chunk_id: UUID (nullable, for hierarchical)
  - metadata: jsonb
  - created_at: timestamp
```

#### 5.1.3 Test Schema

```python
Test:
  - id: UUID (primary key)
  - test_type: enum (single, batch)
  - query: text
  - strategies: array[string]
  - configuration: jsonb
  - status: enum (pending, running, completed, failed)
  - started_at: timestamp
  - completed_at: timestamp (nullable)
  - created_by: string
  - created_at: timestamp
```

#### 5.1.4 Strategy Result Schema

```python
StrategyResult:
  - id: UUID (primary key)
  - test_id: UUID (foreign key)
  - strategy_name: string
  - answer: text
  - retrieved_chunks: jsonb (array of chunk IDs and scores)
  - metrics: jsonb
  - execution_time: float (seconds)
  - token_usage: jsonb {input: int, output: int, total: int}
  - cost: float
  - status: enum (success, error, timeout)
  - error_message: text (nullable)
  - created_at: timestamp
```

#### 5.1.5 Ground Truth Schema

```python
GroundTruth:
  - id: UUID (primary key)
  - question: text
  - expected_answer: text
  - source_documents: array[UUID] (document IDs)
  - difficulty: enum (easy, medium, hard)
  - category: string
  - tags: array[string]
  - notes: text
  - created_at: timestamp
  - updated_at: timestamp
```

#### 5.1.6 Evaluation Schema

```python
Evaluation:
  - id: UUID (primary key)
  - strategy_result_id: UUID (foreign key)
  - ground_truth_id: UUID (foreign key, nullable)
  - metrics: jsonb {
      faithfulness: float,
      answer_relevancy: float,
      context_recall: float,
      context_precision: float,
      ...
    }
  - is_correct: boolean
  - manual_score: integer (1-5, nullable)
  - evaluator_notes: text
  - created_at: timestamp
```

### 5.2 Data Volume Estimates

#### Initial Dataset (Test Phase)
- Documents: 100-150 filings
- Companies: 20
- Chunks: ~50,000 (assuming avg 400 chunks per filing)
- Embeddings: ~50,000 vectors × 1536 dimensions = ~300MB
- Raw text: ~5-10GB

#### Full Dataset (Production Phase)
- Documents: 2,500 filings (500 companies × 5 years × 1 filing/year avg)
- Chunks: ~1,000,000
- Embeddings: ~1,000,000 vectors = ~6GB
- Raw text: ~100-150GB

#### Test Results
- Tests: 10,000 tests
- Strategy Results: 60,000 (6 strategies × 10,000 tests)
- Evaluations: 60,000
- Total test result storage: ~5GB

### 5.3 Data Retention

- Documents: Permanent (until manually deleted)
- Chunks and Embeddings: Permanent
- Test Results: 90 days (configurable)
- Logs: 30 days
- Cache: 7 days (LRU eviction)

### 5.4 Data Migration

- Support for schema migrations (Alembic for Python)
- Export/import functionality for data portability
- Backup and restore procedures

---

## 6. RAG Strategy Specifications

### 6.1 Naive RAG

**Description:** Baseline implementation with simple vector similarity search.

**Architecture:**
1. Query → Embedding
2. Vector similarity search (top-K)
3. Retrieved chunks → Context
4. LLM generation

**Parameters:**
- `top_k`: 5 (default)
- `similarity_threshold`: 0.7
- `embedding_model`: "text-embedding-3-small"
- `llm_model`: "gpt-4-turbo"
- `temperature`: 0.1
- `max_tokens`: 500

**Implementation Notes:**
- Use cosine similarity for vector search
- Simple prompt template
- No reranking or refinement

### 6.2 Hybrid Search RAG

**Description:** Combines BM25 (keyword) and vector search for better retrieval.

**Architecture:**
1. Query → [Embedding, Keywords]
2. Parallel search:
   - Vector similarity (top-K)
   - BM25 keyword search (top-K)
3. Fusion (Reciprocal Rank Fusion)
4. Reranking (optional)
5. LLM generation

**Parameters:**
- `vector_top_k`: 10
- `bm25_top_k`: 10
- `final_top_k`: 5
- `fusion_method`: "reciprocal_rank_fusion"
- `rrf_rank_constant`: 60
- `bm25_b`: 0.75 (length normalization)
- `bm25_k1`: 1.2 (term frequency saturation)

**Implementation Notes:**
- Use rank-bm25 library for BM25
- RRF formula: `score = sum(1 / (k + rank))`
- Optional cross-encoder reranking

### 6.3 Semantic Chunking RAG

**Description:** Uses semantic boundaries for chunking instead of fixed tokens.

**Architecture:**
1. Document → Sentences (spaCy)
2. Group semantically similar sentences
3. Create chunks at semantic boundaries
4. Standard RAG pipeline

**Parameters:**
- `similarity_threshold`: 0.75 (for grouping)
- `min_chunk_size`: 200 tokens
- `max_chunk_size`: 1000 tokens
- `embedding_model`: "sentence-transformers/all-MiniLM-L6-v2"

**Implementation Notes:**
- Use sentence embeddings to compute similarity
- Break chunks when similarity drops below threshold
- Preserve sentence integrity

### 6.4 Parent Document Retrieval

**Description:** Retrieve small chunks but provide larger parent context to LLM.

**Architecture:**
1. Create small chunks (128 tokens) for retrieval
2. Create large parent chunks (512 tokens)
3. Retrieve small chunks
4. Expand to parent chunks
5. LLM generation with parent context

**Parameters:**
- `small_chunk_size`: 128 tokens
- `parent_chunk_size`: 512 tokens
- `overlap`: 20 tokens
- `top_k_small`: 10
- `top_k_parent`: 5

**Implementation Notes:**
- Store child-parent relationships
- Deduplicate parent chunks if multiple children retrieved
- Balance between precision and context

### 6.5 Self-RAG

**Description:** RAG with self-reflection and self-correction.

**Architecture:**
1. Query → Initial retrieval
2. Relevance check (LLM evaluates retrieved docs)
3. If relevant: Generate answer
4. Self-critique (LLM checks answer quality)
5. If low quality: Re-retrieve or refine
6. Final answer

**Parameters:**
- `relevance_threshold`: 0.7
- `quality_threshold`: 0.8
- `max_iterations`: 3
- `critique_prompt`: (template for self-evaluation)

**Special Tokens:**
- `[Relevant]` / `[Irrelevant]` - for document relevance
- `[Supported]` / `[Partially Supported]` / `[Not Supported]` - for factual support
- `[Useful]` / `[Not Useful]` - for answer utility

**Implementation Notes:**
- LLM generates reflection tokens
- Parse tokens to decide next action
- Track iterations to prevent infinite loops

### 6.6 Corrective RAG (CRAG)

**Description:** RAG with retrieval evaluation and correction.

**Architecture:**
1. Query → Retrieval
2. Evaluate retrieved docs (lightweight model)
3. Classify: Correct / Incorrect / Ambiguous
4. Actions:
   - Correct: Use docs
   - Incorrect: Discard, re-retrieve
   - Ambiguous: Web search or expand retrieval
5. Knowledge refinement (strip irrelevant parts)
6. LLM generation

**Parameters:**
- `evaluator_model`: "cross-encoder/ms-marco-MiniLM-L-6-v2"
- `correct_threshold`: 0.8
- `incorrect_threshold`: 0.3
- `enable_web_search`: false (for SEC data)
- `strip_granularity`: "sentence"

**Implementation Notes:**
- Train/use evaluator model to score relevance
- Web search only if enabled and data not found
- Strip sentences with low relevance scores

### 6.7 RAPTOR

**Description:** Hierarchical RAG with recursive summarization.

**Architecture:**
1. Document → Chunks (leaf nodes)
2. Embed chunks
3. Cluster chunks (k-means or hierarchical)
4. Summarize each cluster → Parent nodes
5. Repeat clustering and summarization → Higher levels
6. Build tree structure
7. Retrieval: Query both leaves and parent nodes
8. LLM generation

**Parameters:**
- `max_levels`: 3
- `clustering_algorithm`: "gaussian_mixture" or "hierarchical"
- `cluster_size`: 10-20 chunks per cluster
- `summarization_model`: "gpt-3.5-turbo"
- `retrieval_mode`: "collapsed_tree" or "tree_traversal"

**Implementation Notes:**
- Use umap for dimensionality reduction before clustering
- Store tree structure (parent-child relationships)
- Collapsed tree: Retrieve from all levels
- Tree traversal: Start at top, drill down

### 6.8 GraphRAG

**Description:** RAG using knowledge graph for structured retrieval.

**Architecture:**
1. Document → Entity extraction (NER)
2. Relation extraction
3. Build knowledge graph (Neo4j)
4. Query → Cypher query or graph traversal
5. Retrieve relevant subgraph
6. LLM generation with graph context

**Parameters:**
- `entity_types`: ["COMPANY", "PERSON", "MONEY", "DATE", "METRIC"]
- `relation_types`: ["REPORTED", "ACQUIRED", "SOLD", "INCREASED", "DECREASED"]
- `max_depth`: 2 (for graph traversal)
- `ner_model`: "spaCy en_core_web_lg"

**Implementation Notes:**
- Extract entities using spaCy or fine-tuned model
- Use GPT-4 to extract relationships
- Store in Neo4j graph database
- Convert NL query to Cypher or use vector+graph hybrid

### 6.9 Agentic RAG

**Description:** Multi-agent system with planning and tool use.

**Architecture:**
1. Query → Planner Agent
2. Planner creates multi-step plan
3. Agents:
   - Retriever Agent (chooses retrieval strategy)
   - Validator Agent (checks answer quality)
   - Synthesizer Agent (combines results)
4. Execute plan with agent collaboration
5. Final answer

**Parameters:**
- `agent_framework`: "ReAct" or "Plan-and-Execute"
- `max_iterations`: 5
- `tools`: ["vector_search", "keyword_search", "graph_query", "calculator"]
- `planner_model`: "gpt-4-turbo"
- `executor_model`: "gpt-4-turbo"

**Implementation Notes:**
- Use LangGraph for agent orchestration
- Define clear tool interfaces
- Implement feedback loop between agents
- Track agent decisions for interpretability

### 6.10 Multi-Query RAG

**Description:** Generate multiple query variations for comprehensive retrieval.

**Architecture:**
1. Query → LLM generates 3-5 variations
2. Retrieve for each variation in parallel
3. Combine and deduplicate results
4. Rerank combined results
5. LLM generation

**Parameters:**
- `num_variations`: 3
- `variation_temperature`: 0.7
- `deduplication_threshold`: 0.95 (cosine similarity)
- `final_top_k`: 5

**Implementation Notes:**
- Prompt LLM to generate diverse reformulations
- Use async for parallel retrieval
- Deduplicate based on chunk similarity

### 6.11 Reranking RAG

**Description:** Initial retrieval followed by cross-encoder reranking.

**Architecture:**
1. Query → Initial retrieval (top-20)
2. Cross-encoder reranking (score query-chunk pairs)
3. Select top-K after reranking
4. LLM generation

**Parameters:**
- `initial_top_k`: 20
- `final_top_k`: 5
- `reranker_model`: "cross-encoder/ms-marco-MiniLM-L-12-v2"

**Implementation Notes:**
- First stage: Fast bi-encoder (vector search)
- Second stage: Slow but accurate cross-encoder
- Significant improvement in relevance

### 6.12 HyDE (Hypothetical Document Embeddings)

**Description:** Generate hypothetical answer, then retrieve similar documents.

**Architecture:**
1. Query → LLM generates hypothetical answer
2. Embed hypothetical answer
3. Retrieve documents similar to hypothetical answer
4. LLM generates final answer with retrieved docs

**Parameters:**
- `hyde_prompt`: "Write a detailed answer to: {query}"
- `hyde_temperature`: 0.5
- `top_k`: 5

**Implementation Notes:**
- Hypothetical answer acts as better query representation
- Works well for complex questions
- Two LLM calls (hypothesis + final answer)

---

## 7. User Interface Requirements

### 7.1 Layout and Navigation

#### 7.1.1 Main Navigation
- Sidebar navigation (collapsible)
- Menu items:
  - Dashboard
  - Strategy Comparison
  - Batch Testing
  - Analytics
  - Data Management
  - Configuration
  - Help / Documentation

#### 7.1.2 Responsive Design
- Desktop: Full layout with sidebar
- Tablet: Collapsible sidebar
- Mobile: Bottom navigation (read-only mode)

### 7.2 Component Specifications

#### 7.2.1 Query Input Component
**Features:**
- Textarea with auto-resize
- Character count
- Syntax highlighting for keywords (optional)
- Recent queries dropdown
- Clear button

**Styling:**
- Border radius: 8px
- Padding: 12px
- Font: Monospace for queries
- Placeholder text with example

#### 7.2.2 Strategy Selector Component
**Features:**
- Checkboxes for each strategy
- "Select All" / "Deselect All"
- Strategy info tooltip on hover
- Parameter configuration link per strategy
- Visual indicator of configured vs. default

**Layout:**
- Grid layout (2-3 columns)
- Strategy icon + name
- Configuration badge

#### 7.2.3 Results Card Component
**Features:**
- Strategy name header
- Answer text (expandable)
- Metric badges (accuracy, latency, cost)
- Status indicator (success, error, running)
- Action buttons (view details, copy, export)

**Styling:**
- Card shadow
- Border color based on performance
- Loading skeleton during execution

#### 7.2.4 Metrics Display Component
**Features:**
- Metric name + value
- Visual indicator (progress bar, color)
- Tooltip with explanation
- Comparison to other strategies (if applicable)

**Metrics Format:**
- Percentages: "85%" with progress bar
- Time: "1.8s" with clock icon
- Cost: "$0.03" with dollar icon

#### 7.2.5 Chart Component
**Features:**
- Interactive tooltips
- Legend (toggle series)
- Zoom and pan
- Export as image
- Responsive sizing

**Chart Types:**
- Line chart (trends)
- Bar chart (comparisons)
- Scatter plot (correlations)
- Radar chart (multi-metric)

### 7.3 Color Scheme

**Primary Colors:**
- Primary: #3B82F6 (blue)
- Secondary: #10B981 (green)
- Accent: #F59E0B (amber)
- Error: #EF4444 (red)
- Warning: #F59E0B (amber)
- Success: #10B981 (green)

**Background:**
- Background: #F9FAFB (light gray)
- Card: #FFFFFF (white)
- Sidebar: #1F2937 (dark gray)

**Text:**
- Primary: #111827 (near black)
- Secondary: #6B7280 (gray)
- Disabled: #9CA3AF (light gray)

**Performance Indicators:**
- Excellent: #10B981 (green)
- Good: #3B82F6 (blue)
- Average: #F59E0B (amber)
- Poor: #EF4444 (red)

### 7.4 Typography

**Fonts:**
- Headings: Inter, sans-serif
- Body: Inter, sans-serif
- Code: JetBrains Mono, monospace

**Font Sizes:**
- H1: 2.5rem (40px)
- H2: 2rem (32px)
- H3: 1.5rem (24px)
- Body: 1rem (16px)
- Small: 0.875rem (14px)
- Tiny: 0.75rem (12px)

### 7.5 Interaction Patterns

#### 7.5.1 Loading States
- Skeleton screens for content loading
- Spinner for actions (button clicks)
- Progress bar for long operations
- Estimated time remaining

#### 7.5.2 Error Handling
- Toast notifications for errors
- Inline error messages for forms
- Retry buttons
- Error details expandable

#### 7.5.3 Feedback
- Toast notifications (success, info, warning, error)
- Auto-dismiss after 5 seconds
- Dismiss button
- Action buttons in toasts (optional)

#### 7.5.4 Tooltips
- Appear on hover (desktop)
- Appear on tap (mobile)
- Delay: 500ms
- Arrow pointing to element
- Max-width: 300px

---

## 8. API Specifications

### 8.1 REST API Endpoints

#### 8.1.1 Authentication
**Endpoint:** `POST /api/auth/token`  
**Description:** Obtain API token  
**Request:**
```json
{
  "username": "user@example.com",
  "password": "securepassword"
}
```
**Response:**
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

#### 8.1.2 Document Management

**List Documents**
- **Endpoint:** `GET /api/documents`
- **Query Params:**
  - `company`: Filter by company ticker
  - `filing_type`: Filter by filing type (10-K, 10-Q, 8-K)
  - `start_date`: Filter by filing date (YYYY-MM-DD)
  - `end_date`: Filter by filing date (YYYY-MM-DD)
  - `page`: Page number (default: 1)
  - `per_page`: Items per page (default: 20)
- **Response:**
```json
{
  "data": [
    {
      "id": "uuid",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "cik": "0000320193",
      "filing_type": "10-K",
      "filing_date": "2024-10-27",
      "period_of_report": "2024-09-30",
      "file_size": 1234567,
      "created_at": "2024-11-01T10:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 100,
    "pages": 5
  }
}
```

**Get Document**
- **Endpoint:** `GET /api/documents/{id}`
- **Response:**
```json
{
  "id": "uuid",
  "company_name": "Apple Inc.",
  "ticker": "AAPL",
  "cik": "0000320193",
  "filing_type": "10-K",
  "filing_date": "2024-10-27",
  "url": "https://sec.gov/...",
  "sections": {
    "Item 1": "Business overview...",
    "Item 7": "Management discussion..."
  },
  "metadata": {
    "word_count": 50000,
    "page_count": 120
  }
}
```

**Ingest Documents**
- **Endpoint:** `POST /api/documents/ingest`
- **Request:** (multipart/form-data)
  - `files`: Array of files
  - `metadata`: JSON with company info (optional)
- **Response:**
```json
{
  "job_id": "uuid",
  "status": "processing",
  "total_files": 10,
  "estimated_time": "15 minutes"
}
```

**Get Ingestion Status**
- **Endpoint:** `GET /api/documents/ingest/{job_id}`
- **Response:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "processed": 10,
  "total": 10,
  "failed": 0,
  "errors": []
}
```

#### 8.1.3 Test Execution

**Run Single Test**
- **Endpoint:** `POST /api/tests/single`
- **Request:**
```json
{
  "query": "What was Apple's revenue in Q4 2023?",
  "strategies": ["naive_rag", "hybrid_search", "self_rag"],
  "configuration": {
    "naive_rag": {
      "top_k": 5,
      "temperature": 0.1
    },
    "hybrid_search": {
      "vector_top_k": 10,
      "bm25_top_k": 10
    }
  }
}
```
- **Response:**
```json
{
  "test_id": "uuid",
  "status": "running",
  "strategies": ["naive_rag", "hybrid_search", "self_rag"],
  "estimated_time": "20 seconds"
}
```

**Get Test Results**
- **Endpoint:** `GET /api/tests/{test_id}`
- **Response:**
```json
{
  "test_id": "uuid",
  "query": "What was Apple's revenue in Q4 2023?",
  "status": "completed",
  "results": [
    {
      "strategy": "naive_rag",
      "answer": "Apple's revenue in Q4 2023 was $119.6 billion.",
      "metrics": {
        "faithfulness": 0.95,
        "answer_relevancy": 0.92,
        "context_precision": 0.88,
        "context_recall": 0.90
      },
      "execution_time": 1.2,
      "token_usage": {
        "input": 1500,
        "output": 50,
        "total": 1550
      },
      "cost": 0.02,
      "retrieved_chunks": [
        {
          "chunk_id": "uuid",
          "text": "Total net sales were $119,575 million...",
          "score": 0.91,
          "document_id": "uuid"
        }
      ]
    }
  ],
  "best_strategy": "hybrid_search",
  "completed_at": "2024-02-26T10:05:30Z"
}
```

**Run Batch Test**
- **Endpoint:** `POST /api/tests/batch`
- **Request:**
```json
{
  "queries": [
    {
      "question": "What was Apple's revenue in Q4 2023?",
      "ground_truth_id": "uuid"
    },
    {
      "question": "Microsoft cloud growth YoY 2024?",
      "ground_truth_id": "uuid"
    }
  ],
  "strategies": ["naive_rag", "hybrid_search"],
  "configuration": {}
}
```
- **Response:**
```json
{
  "batch_id": "uuid",
  "status": "queued",
  "total_queries": 2,
  "total_tests": 4,
  "estimated_time": "5 minutes"
}
```

#### 8.1.4 Ground Truth Management

**List Ground Truth**
- **Endpoint:** `GET /api/groundtruth`
- **Query Params:**
  - `category`: Filter by category
  - `difficulty`: Filter by difficulty
  - `tags`: Filter by tags (comma-separated)
  - `page`, `per_page`
- **Response:**
```json
{
  "data": [
    {
      "id": "uuid",
      "question": "What was Apple's revenue in Q4 2023?",
      "expected_answer": "$119.6 billion",
      "source_documents": ["uuid1", "uuid2"],
      "difficulty": "easy",
      "category": "revenue",
      "tags": ["apple", "q4", "2023"]
    }
  ],
  "pagination": {...}
}
```

**Create Ground Truth**
- **Endpoint:** `POST /api/groundtruth`
- **Request:**
```json
{
  "question": "What was Apple's revenue in Q4 2023?",
  "expected_answer": "$119.6 billion",
  "source_documents": ["uuid1", "uuid2"],
  "difficulty": "easy",
  "category": "revenue",
  "tags": ["apple", "q4", "2023"],
  "notes": "From 10-K filing"
}
```
- **Response:** Created ground truth object

#### 8.1.5 Analytics

**Get Performance Analytics**
- **Endpoint:** `GET /api/analytics/performance`
- **Query Params:**
  - `start_date`, `end_date`
  - `strategies`: Filter by strategies
  - `metric`: Metric to analyze (accuracy, latency, cost)
- **Response:**
```json
{
  "metric": "accuracy",
  "strategies": [
    {
      "name": "naive_rag",
      "average": 0.78,
      "median": 0.80,
      "std_dev": 0.12,
      "min": 0.45,
      "max": 0.95,
      "trend": "increasing"
    }
  ],
  "time_series": [
    {
      "date": "2024-02-20",
      "naive_rag": 0.75,
      "hybrid_search": 0.88
    }
  ]
}
```

**Get Cost Analytics**
- **Endpoint:** `GET /api/analytics/costs`
- **Response:**
```json
{
  "total_cost": 125.50,
  "cost_by_strategy": {
    "naive_rag": 20.00,
    "hybrid_search": 35.50,
    "agentic_rag": 70.00
  },
  "cost_breakdown": {
    "embedding": 15.00,
    "llm_calls": 110.50
  },
  "cost_trend": [...]
}
```

#### 8.1.6 Export

**Export Test Results**
- **Endpoint:** `POST /api/export/results`
- **Request:**
```json
{
  "test_ids": ["uuid1", "uuid2"],
  "format": "csv",
  "include_chunks": false
}
```
- **Response:** File download (CSV/JSON)

**Generate Report**
- **Endpoint:** `POST /api/export/report`
- **Request:**
```json
{
  "test_ids": ["uuid1", "uuid2"],
  "format": "pdf",
  "include_charts": true,
  "template": "detailed"
}
```
- **Response:** PDF file download

### 8.2 WebSocket API

**Connection URL:** `wss://api.example.com/ws?token={auth_token}`

**Event Types:**

**Client → Server:**
```json
{
  "type": "subscribe",
  "channels": ["test.{test_id}", "batch.{batch_id}"]
}
```

**Server → Client:**

**Test Started:**
```json
{
  "type": "test.started",
  "test_id": "uuid",
  "strategies": ["naive_rag", "hybrid_search"],
  "timestamp": "2024-02-26T10:00:00Z"
}
```

**Progress Update:**
```json
{
  "type": "test.progress",
  "test_id": "uuid",
  "completed_strategies": 2,
  "total_strategies": 6,
  "percent_complete": 33
}
```

**Strategy Complete:**
```json
{
  "type": "test.strategy.complete",
  "test_id": "uuid",
  "strategy": "naive_rag",
  "result": {
    "answer": "...",
    "metrics": {...},
    "execution_time": 1.2
  }
}
```

**Test Complete:**
```json
{
  "type": "test.complete",
  "test_id": "uuid",
  "status": "success",
  "best_strategy": "hybrid_search"
}
```

**Error:**
```json
{
  "type": "test.error",
  "test_id": "uuid",
  "error": "Connection timeout",
  "strategy": "agentic_rag"
}
```

---

## 9. Evaluation Metrics

### 9.1 Retrieval Metrics

#### 9.1.1 Precision@K
**Definition:** Fraction of retrieved chunks that are relevant.

**Formula:**
```
Precision@K = (# relevant chunks in top-K) / K
```

**Implementation:**
- Requires ground truth relevant chunks
- Calculated per query
- Averaged across all queries

**Target:** >0.80

#### 9.1.2 Recall@K
**Definition:** Fraction of all relevant chunks that are retrieved.

**Formula:**
```
Recall@K = (# relevant chunks retrieved) / (total # relevant chunks)
```

**Target:** >0.70

#### 9.1.3 MRR (Mean Reciprocal Rank)
**Definition:** Average of reciprocal ranks of first relevant result.

**Formula:**
```
MRR = (1/n) * Σ(1 / rank_i)
```
where `rank_i` is position of first relevant result for query i.

**Target:** >0.75

#### 9.1.4 NDCG (Normalized Discounted Cumulative Gain)
**Definition:** Measures ranking quality considering position.

**Formula:**
```
DCG@K = Σ(rel_i / log2(i + 1))
NDCG@K = DCG@K / IDCG@K
```
where `rel_i` is relevance of item at position i.

**Target:** >0.80

#### 9.1.5 Context Recall
**Definition:** Measures if all relevant information was retrieved.

**Formula:**
```
Context Recall = (# ground truth sentences in retrieved context) / (total # ground truth sentences)
```

**Target:** >0.85

#### 9.1.6 Context Precision
**Definition:** Measures if retrieved context is relevant.

**Formula:**
```
Context Precision = (# relevant sentences in context) / (total # sentences in context)
```

**Target:** >0.80

### 9.2 Generation Metrics

#### 9.2.1 Faithfulness
**Definition:** Measures if answer is grounded in retrieved context.

**Calculation:**
- Extract claims from answer
- Check if each claim is supported by context
- Faithfulness = (# supported claims) / (total # claims)

**Implementation:**
- Use LLM to identify claims
- Use LLM to verify support in context

**Target:** >0.90

#### 9.2.2 Answer Relevancy
**Definition:** Measures if answer addresses the query.

**Calculation:**
- Generate embeddings for query and answer
- Compute cosine similarity
- Or: LLM rates relevancy 1-5

**Target:** >0.85

#### 9.2.3 Hallucination Detection
**Definition:** Identifies information not in context.

**Calculation:**
- Extract facts from answer
- Verify each fact against context
- Hallucination rate = (# unsupported facts) / (total # facts)

**Target:** <0.05 (5% or less)

#### 9.2.4 Completeness
**Definition:** Measures if answer covers all aspects of query.

**Calculation:**
- Identify query aspects (manually or via LLM)
- Check if each aspect is addressed
- Completeness = (# aspects addressed) / (total # aspects)

**Target:** >0.85

#### 9.2.5 Correctness (with Ground Truth)
**Definition:** Binary or scaled measure of answer correctness.

**Calculation:**
- Compare against ground truth answer
- Exact match: 1 if identical, 0 otherwise
- Semantic match: Use LLM to judge equivalence (0-1 scale)
- Factual match: Check key facts (e.g., numbers, dates)

**Target:** >0.80

### 9.3 Performance Metrics

#### 9.3.1 Latency
**Components:**
- Retrieval time
- Reranking time (if applicable)
- LLM generation time
- Total end-to-end time

**Targets:**
- Retrieval: <1s
- Generation: <5s
- Total: <10s

#### 9.3.2 Token Usage
**Tracked:**
- Input tokens (prompt + context)
- Output tokens (answer)
- Total tokens

**Calculation:**
- Use tokenizer to count tokens
- Track per LLM call

#### 9.3.3 Cost
**Calculation:**
```
Cost = (input_tokens * input_price) + (output_tokens * output_price) + embedding_cost
```

**Prices (example, GPT-4-turbo):**
- Input: $0.01 / 1K tokens
- Output: $0.03 / 1K tokens
- Embeddings: $0.0001 / 1K tokens

**Target:** <$0.10 per query (for production viability)

#### 9.3.4 Throughput
**Definition:** Queries processed per minute.

**Calculation:**
```
Throughput = 60 / average_latency
```

**Target:** >6 queries/minute (for batch processing)

### 9.4 Cost-Effectiveness Metrics

#### 9.4.1 Cost per Correct Answer
```
Cost per Correct Answer = Total Cost / # Correct Answers
```

#### 9.4.2 Accuracy per Dollar
```
Accuracy per Dollar = Average Accuracy / Average Cost
```

**Target:** Maximize this ratio

### 9.5 Aggregate Metrics

#### 9.5.1 Overall Score
**Weighted combination of metrics:**
```
Overall Score = w1*Accuracy + w2*Faithfulness + w3*Relevancy - w4*Latency - w5*Cost
```

**Default Weights:**
- Accuracy: 0.30
- Faithfulness: 0.25
- Relevancy: 0.20
- Latency penalty: 0.10 (normalized)
- Cost penalty: 0.15 (normalized)

#### 9.5.2 Strategy Ranking
**Based on:**
1. Overall Score (primary)
2. Win rate (% of queries where strategy performed best)
3. Consistency (std deviation of accuracy)

---

## 10. Integration Requirements

### 10.1 LLM Providers

#### 10.1.1 OpenAI
**Models:**
- GPT-4-turbo
- GPT-4
- GPT-3.5-turbo
- text-embedding-3-small
- text-embedding-3-large

**Integration:**
- Use official OpenAI Python SDK
- API key from environment variable
- Retry logic with exponential backoff
- Rate limit handling

**Configuration:**
```python
openai_config = {
    "api_key": os.getenv("OPENAI_API_KEY"),
    "organization": os.getenv("OPENAI_ORG"),
    "max_retries": 3,
    "timeout": 60
}
```

#### 10.1.2 Anthropic
**Models:**
- Claude Opus 4.5
- Claude Sonnet 4.5
- Claude Haiku 4.5

**Integration:**
- Use official Anthropic Python SDK
- Similar retry and rate limit handling

#### 10.1.3 Local Models (Optional)
**Models:**
- Llama 2 70B
- Mistral 7B
- Phi-2

**Integration:**
- Use Ollama or vLLM
- Local inference server
- No API costs

### 10.2 Vector Databases

#### 10.2.1 Qdrant (Primary)
**Features:**
- Fast similarity search
- Filtered search
- Payload storage
- Hybrid search (dense + sparse)

**Integration:**
- Use qdrant-client Python library
- Docker deployment
- HTTP API

**Configuration:**
```python
qdrant_config = {
    "host": "localhost",
    "port": 6333,
    "collection_name": "sec_filings",
    "vector_size": 1536,
    "distance": "Cosine"
}
```

#### 10.2.2 FAISS (Optional)
**Use Case:**
- Specific strategies (e.g., Parent Document)
- Local development
- Benchmarking

### 10.3 Graph Databases

#### 10.3.1 Neo4j (for GraphRAG)
**Integration:**
- Use neo4j Python driver
- Cypher query language
- Docker deployment

**Configuration:**
```python
neo4j_config = {
    "uri": "bolt://localhost:7687",
    "username": "neo4j",
    "password": os.getenv("NEO4J_PASSWORD"),
    "database": "sec_graph"
}
```

### 10.4 Message Queue

#### 10.4.1 Redis + Celery
**Use Case:**
- Batch test job queue
- Async task processing

**Integration:**
- Redis as message broker
- Celery for task workers
- Celery Beat for scheduled tasks

### 10.5 Storage

#### 10.5.1 PostgreSQL
**Use Case:**
- Metadata storage
- Test results
- Ground truth
- User data

**Schema Management:**
- Alembic for migrations
- Versioned schema

#### 10.5.2 Object Storage (S3/MinIO)
**Use Case:**
- Raw document files
- Generated reports
- Backups

**Integration:**
- boto3 for S3 API
- MinIO for local development

---

## 11. Security Requirements

### 11.1 Authentication & Authorization

#### 11.1.1 API Authentication
- API key authentication for API access
- JWT tokens for web UI sessions
- Token expiration and refresh
- API key rotation

#### 11.1.2 Authorization
- Role-based access control (RBAC):
  - Admin: Full access
  - User: Create/run tests, view all results
  - Viewer: Read-only access
- Resource-level permissions

### 11.2 Data Security

#### 11.2.1 Encryption
- HTTPS/TLS for all communications
- Encrypt sensitive data at rest (API keys, passwords)
- Use environment variables for secrets

#### 11.2.2 Input Validation
- Validate all API inputs
- Sanitize user-provided text
- Prevent SQL injection
- Prevent XSS attacks

#### 11.2.3 Rate Limiting
- API rate limiting (100 requests/minute per user)
- WebSocket connection limits
- File upload size limits

### 11.3 Compliance

#### 11.3.1 Data Privacy
- No PII collection (system is for SEC public data)
- GDPR compliance (if applicable)
- Data retention policies

#### 11.3.2 Audit Logging
- Log all API requests
- Log authentication attempts
- Log data modifications
- Retain logs for 90 days

---

## 12. Performance Requirements

### 12.1 Response Time Targets

| Operation | Target (p95) | Max Acceptable |
|-----------|-------------|----------------|
| Dashboard load | 2s | 5s |
| API request | 500ms | 2s |
| Single query test (6 strategies) | 30s | 60s |
| Batch test (100 queries, 6 strategies) | 15 min | 30 min |
| Document ingestion (100 docs) | 30 min | 60 min |
| Export results | 10s | 30s |

### 12.2 Scalability Targets

- **Users:** Support 10 concurrent users
- **Documents:** 100,000+ documents in vector DB
- **Test Results:** 10,000+ test records in database
- **API Throughput:** 50 requests/second
- **Storage:** 50GB total (documents + vectors + results)

### 12.3 Resource Requirements

#### Development Environment
- **CPU:** 4 cores
- **RAM:** 16GB
- **Storage:** 100GB SSD
- **GPU:** Optional (for local embeddings)

#### Production Environment
- **CPU:** 8 cores
- **RAM:** 32GB
- **Storage:** 500GB SSD
- **GPU:** Optional (for local LLMs)

### 12.4 Optimization Strategies

- **Caching:**
  - Cache LLM responses (optional)
  - Cache embedding results
  - Redis for fast access

- **Parallel Processing:**
  - Parallel strategy execution
  - Async retrieval
  - Batch embedding generation

- **Database Optimization:**
  - Indexes on frequently queried fields
  - Connection pooling
  - Query optimization

---

## 13. Testing Requirements

### 13.1 Unit Testing

**Target Coverage:** 80%

**Scope:**
- All utility functions
- RAG strategy implementations
- Evaluation metric calculations
- Data processing functions

**Framework:** pytest

**Example Tests:**
- Test chunking with various inputs
- Test embedding generation
- Test retrieval logic
- Test metric calculations

### 13.2 Integration Testing

**Scope:**
- API endpoints
- Database operations
- LLM API integrations
- Vector database operations

**Framework:** pytest + httpx (for API testing)

**Example Tests:**
- Test document ingestion flow
- Test query execution flow
- Test batch processing
- Test WebSocket events

### 13.3 End-to-End Testing

**Scope:**
- Full user workflows
- UI interactions
- Multi-component flows

**Framework:** Playwright or Cypress

**Example Tests:**
- User creates test, runs it, views results
- User configures strategy, runs test
- Batch test execution

### 13.4 Performance Testing

**Tools:** Locust or k6

**Tests:**
- Load test (10 concurrent users)
- Stress test (find breaking point)
- Spike test (sudden load increase)
- Endurance test (sustained load)

**Metrics:**
- Response time (p50, p95, p99)
- Throughput
- Error rate
- Resource utilization

### 13.5 User Acceptance Testing

**Participants:** 3-5 target users (AI/ML engineers)

**Scenarios:**
- Compare strategies for sample queries
- Evaluate which strategy to use in production
- Understand metric meanings
- Export results for reporting

**Feedback Collection:**
- Usability questionnaire
- Feature requests
- Bug reports

---

## 14. Deployment Requirements

### 14.1 Deployment Architecture

**Option 1: Docker Compose (Local/Single Server)**
```
services:
  - frontend (React app)
  - backend (FastAPI)
  - postgres (metadata DB)
  - qdrant (vector DB)
  - redis (cache + queue)
  - celery-worker (background tasks)
  - neo4j (for GraphRAG, optional)
```

**Option 2: Kubernetes (Cloud)**
- Deployments for each service
- StatefulSets for databases
- Ingress for routing
- Persistent volumes for storage

### 14.2 Environment Configuration

**Environment Variables:**
```
# LLM Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Databases
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=rag_testing
POSTGRES_USER=user
POSTGRES_PASSWORD=password

QDRANT_HOST=localhost
QDRANT_PORT=6333

REDIS_HOST=localhost
REDIS_PORT=6379

NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# Storage
S3_BUCKET=rag-testing-docs
S3_REGION=us-west-2
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...

# Application
APP_ENV=production
LOG_LEVEL=INFO
API_BASE_URL=https://api.example.com
FRONTEND_URL=https://app.example.com
```

### 14.3 CI/CD Pipeline

**Stages:**
1. **Build**
   - Install dependencies
   - Run linters (ESLint, Black)
   - Type checking (TypeScript, mypy)
   - Build Docker images

2. **Test**
   - Run unit tests
   - Run integration tests
   - Code coverage report
   - Security scanning (Snyk, Trivy)

3. **Deploy**
   - Push Docker images to registry
   - Deploy to staging
   - Run E2E tests on staging
   - Manual approval
   - Deploy to production

**Tools:**
- GitHub Actions (CI/CD)
- Docker Hub or AWS ECR (container registry)

### 14.4 Monitoring & Logging

**Logging:**
- Structured JSON logs
- Centralized logging (ELK stack or CloudWatch)
- Log rotation and retention

**Monitoring:**
- Application metrics (Prometheus)
- Visualization (Grafana)
- Alerts (PagerDuty or email)

**Metrics to Monitor:**
- Request rate and latency
- Error rate
- Database connection pool
- Queue length
- Disk usage
- Memory usage

**Alerts:**
- Error rate >5%
- API latency p95 >2s
- Queue length >100
- Disk usage >80%

### 14.5 Backup & Recovery

**Backup:**
- PostgreSQL: Daily automated backups
- Vector DB: Weekly backups
- Documents: Sync to S3
- Retention: 30 days

**Recovery:**
- Documented restore procedures
- Regular restore testing (quarterly)
- RPO (Recovery Point Objective): 24 hours
- RTO (Recovery Time Objective): 4 hours

---

## 15. Timeline & Milestones

### Phase 1: Foundation (Weeks 1-3)

**Week 1: Setup & Data Pipeline**
- Set up development environment
- Initialize repositories (frontend, backend)
- Set up Docker Compose
- Implement document ingestion pipeline
- Implement chunking strategies
- **Deliverable:** Ingest 100 sample SEC filings

**Week 2: Core RAG Strategies**
- Implement Naive RAG
- Implement Hybrid Search RAG
- Implement Parent Document Retrieval
- Set up vector database (Qdrant)
- **Deliverable:** 3 working RAG strategies

**Week 3: Evaluation Framework**
- Implement evaluation metrics
- Create ground truth dataset (50 queries)
- Implement strategy execution orchestrator
- **Deliverable:** Automatic evaluation pipeline

### Phase 2: Advanced Strategies (Weeks 4-6)

**Week 4: Self-Corrective Strategies**
- Implement Self-RAG
- Implement Corrective RAG (CRAG)
- **Deliverable:** 5 working strategies

**Week 5: Hierarchical & Graph**
- Implement RAPTOR
- Implement GraphRAG (basic)
- Set up Neo4j
- **Deliverable:** 7 working strategies

**Week 6: Agentic & Advanced**
- Implement Agentic RAG
- Implement Multi-Query RAG
- Implement Reranking RAG
- **Deliverable:** 10+ working strategies

### Phase 3: UI & API (Weeks 7-9)

**Week 7: Backend API**
- Implement REST API endpoints
- Implement WebSocket support
- Add authentication
- Write API tests
- **Deliverable:** Complete backend API

**Week 8: Frontend Foundation**
- Set up React app
- Implement routing
- Create reusable components
- Implement dashboard view
- **Deliverable:** Working dashboard

**Week 9: Comparison & Results Views**
- Implement strategy comparison view
- Implement detailed analysis view
- Implement batch testing view
- **Deliverable:** Complete core UI

### Phase 4: Analytics & Polish (Weeks 10-12)

**Week 10: Analytics Dashboard**
- Implement charts and visualizations
- Add filtering and date range selection
- Implement export functionality
- **Deliverable:** Analytics dashboard

**Week 11: Configuration & Settings**
- Implement configuration panel
- Add ground truth management UI
- Add strategy parameter tuning
- **Deliverable:** Configuration system

**Week 12: Testing & Documentation**
- Write E2E tests
- Performance testing and optimization
- Write user documentation
- Create video demos
- **Deliverable:** Production-ready v1.0

### Release Schedule

- **v0.1 (Week 3):** Core functionality (3 strategies)
- **v0.5 (Week 6):** All strategies implemented
- **v0.8 (Week 9):** Complete UI
- **v1.0 (Week 12):** Production release

---

## 16. Risks & Mitigation

### 16.1 Technical Risks

#### Risk 1: LLM API Rate Limits
**Probability:** Medium  
**Impact:** High  
**Mitigation:**
- Implement exponential backoff and retry logic
- Use multiple API keys (if allowed)
- Cache responses when appropriate
- Implement request queuing
- Consider local LLM fallback

#### Risk 2: Vector DB Performance at Scale
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Benchmark Qdrant with large datasets early
- Optimize indexing parameters
- Consider sharding for large datasets
- Have fallback to FAISS for certain strategies

#### Risk 3: Complex Strategy Implementation
**Probability:** High  
**Impact:** Medium  
**Mitigation:**
- Start with simpler strategies first
- Prototype each strategy independently
- Allocate buffer time (20%) for debugging
- Consult research papers and reference implementations

#### Risk 4: Frontend Performance
**Probability:** Low  
**Impact:** Low  
**Mitigation:**
- Use React performance best practices
- Lazy load components
- Paginate large result sets
- Implement virtual scrolling for long lists

### 16.2 Schedule Risks

#### Risk 5: Scope Creep
**Probability:** Medium  
**Impact:** High  
**Mitigation:**
- Clearly define MVP vs. nice-to-have features
- Use phased approach (v0.1 → v1.0)
- Strict change control process
- Defer non-critical features to v1.1

#### Risk 6: Integration Delays
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Early integration of external services
- Mocked services for parallel development
- Buffer time for integration debugging

### 16.3 Resource Risks

#### Risk 7: LLM API Costs
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Set cost limits and alerts
- Use cheaper models for testing/development
- Implement caching aggressively
- Monitor costs daily

#### Risk 8: Compute Resources
**Probability:** Low  
**Impact:** Low  
**Mitigation:**
- Right-size infrastructure
- Use spot instances for batch processing
- Optimize code for efficiency

### 16.4 User Acceptance Risks

#### Risk 9: UI Complexity
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- User testing early and often
- Follow established UI/UX patterns
- Provide tooltips and help text
- Create video tutorials

#### Risk 10: Metric Interpretation
**Probability:** High  
**Impact:** Low  
**Mitigation:**
- Clear metric explanations in UI
- Default to simple, intuitive metrics
- Provide examples and benchmarks
- Offer guided interpretation

---

## 17. Appendices

### Appendix A: Glossary

**Terms:**
- **RAG:** Retrieval-Augmented Generation
- **LLM:** Large Language Model
- **Embedding:** Vector representation of text
- **Chunking:** Splitting documents into smaller pieces
- **Vector DB:** Database optimized for similarity search
- **Top-K:** Retrieve top K most similar results
- **BM25:** Traditional keyword-based ranking algorithm
- **RRF:** Reciprocal Rank Fusion
- **RAPTOR:** Recursive Abstractive Processing for Tree-Organized Retrieval
- **HyDE:** Hypothetical Document Embeddings
- **CRAG:** Corrective Retrieval-Augmented Generation
- **Self-RAG:** Self-Reflective RAG with evaluation loops
- **GraphRAG:** RAG using knowledge graphs
- **Agentic RAG:** Multi-agent RAG system
- **Faithfulness:** Whether answer is grounded in context
- **Hallucination:** LLM generating unsupported information
- **Ground Truth:** Verified correct answer for testing

### Appendix B: Reference Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER                                     │
└────────────────────┬────────────────────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────────────────────┐
│                    FRONTEND LAYER                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ React App    │  │ WebSocket    │  │ Chart Libraries      │  │
│  │ (TypeScript) │  │ Client       │  │ (Recharts)           │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└────────────────────┬────────────────────────────────────────────┘
                     │ HTTPS / WSS
┌────────────────────┴────────────────────────────────────────────┐
│                     API GATEWAY                                  │
│  (Authentication, Rate Limiting, Routing)                        │
└────────────────────┬────────────────────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────────────────────┐
│                   BACKEND LAYER                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Application                     │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐  │  │
│  │  │ API Routes   │  │ WebSocket    │  │ Background    │  │  │
│  │  │              │  │ Handlers     │  │ Tasks         │  │  │
│  │  └──────────────┘  └──────────────┘  └───────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Strategy Orchestrator                         │  │
│  │  (Parallel Execution, Timeout Handling, Results Agg)      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                RAG Strategy Modules                        │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌──────────────┐   │  │
│  │  │ Naive   │ │ Hybrid  │ │ Self-   │ │ Agentic      │   │  │
│  │  │ RAG     │ │ Search  │ │ RAG     │ │ RAG          │   │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └──────────────┘   │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌──────────────┐   │  │
│  │  │ RAPTOR  │ │ Graph   │ │ Multi-  │ │ Reranking    │   │  │
│  │  │         │ │ RAG     │ │ Query   │ │ RAG          │   │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └──────────────┘   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                Evaluation Engine                           │  │
│  │  (Metrics Calculation, Ground Truth Comparison)           │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────────────────────┐
│                    SERVICE LAYER                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ LLM Services │  │ Embedding    │  │ Cache Layer          │  │
│  │ (OpenAI,     │  │ Services     │  │ (Redis)              │  │
│  │  Anthropic)  │  │              │  │                      │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└────────────────────┬────────────────────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────────────────────┐
│                    DATA LAYER                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ PostgreSQL   │  │ Qdrant       │  │ Neo4j                │  │
│  │ (Metadata)   │  │ (Vectors)    │  │ (Knowledge Graph)    │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐                             │
│  │ MinIO/S3     │  │ Redis        │                             │
│  │ (Documents)  │  │ (Queue)      │                             │
│  └──────────────┘  └──────────────┘                             │
└─────────────────────────────────────────────────────────────────┘
```

### Appendix C: Sample Configuration File

```yaml
# config.yaml

llm:
  default_provider: openai
  providers:
    openai:
      api_key: ${OPENAI_API_KEY}
      models:
        - gpt-4-turbo
        - gpt-3.5-turbo
      max_retries: 3
      timeout: 60
    
    anthropic:
      api_key: ${ANTHROPIC_API_KEY}
      models:
        - claude-sonnet-4-5-20250929
      max_retries: 3
      timeout: 60

embeddings:
  default_model: text-embedding-3-small
  models:
    - name: text-embedding-3-small
      provider: openai
      dimension: 1536
    - name: all-MiniLM-L6-v2
      provider: sentence-transformers
      dimension: 384

vector_db:
  provider: qdrant
  host: localhost
  port: 6333
  collection_name: sec_filings
  distance_metric: cosine

database:
  host: localhost
  port: 5432
  name: rag_testing
  user: ${POSTGRES_USER}
  password: ${POSTGRES_PASSWORD}
  pool_size: 10

cache:
  provider: redis
  host: localhost
  port: 6379
  ttl: 604800  # 7 days

strategies:
  naive_rag:
    enabled: true
    default_params:
      top_k: 5
      similarity_threshold: 0.7
      temperature: 0.1
      max_tokens: 500
  
  hybrid_search:
    enabled: true
    default_params:
      vector_top_k: 10
      bm25_top_k: 10
      final_top_k: 5
      fusion_method: reciprocal_rank_fusion
  
  self_rag:
    enabled: true
    default_params:
      relevance_threshold: 0.7
      quality_threshold: 0.8
      max_iterations: 3
  
  # ... other strategies

evaluation:
  metrics:
    - faithfulness
    - answer_relevancy
    - context_recall
    - context_precision
  
  auto_evaluate: true
  
  thresholds:
    faithfulness_min: 0.9
    hallucination_max: 0.05

performance:
  max_concurrent_strategies: 6
  strategy_timeout: 60  # seconds
  batch_size: 10
  max_workers: 4

api:
  host: 0.0.0.0
  port: 8000
  cors_origins:
    - http://localhost:3000
    - https://app.example.com
  rate_limit: 100  # requests per minute
```

### Appendix D: Database Schema (SQL)

```sql
-- documents table
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name VARCHAR(255) NOT NULL,
    ticker VARCHAR(10) NOT NULL,
    cik VARCHAR(10) NOT NULL,
    filing_type VARCHAR(10) NOT NULL,
    filing_date DATE NOT NULL,
    period_of_report DATE,
    accession_number VARCHAR(50) UNIQUE NOT NULL,
    url TEXT,
    raw_text TEXT,
    processed_text TEXT,
    sections JSONB,
    metadata JSONB,
    file_size INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_documents_ticker ON documents(ticker);
CREATE INDEX idx_documents_filing_type ON documents(filing_type);
CREATE INDEX idx_documents_filing_date ON documents(filing_date);

-- chunks table
CREATE TABLE chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_tokens INTEGER,
    chunk_type VARCHAR(50),
    section_name VARCHAR(255),
    parent_chunk_id UUID REFERENCES chunks(id),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_chunks_document_id ON chunks(document_id);
CREATE INDEX idx_chunks_parent_id ON chunks(parent_chunk_id);

-- tests table
CREATE TABLE tests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_type VARCHAR(20) NOT NULL,
    query TEXT NOT NULL,
    strategies TEXT[] NOT NULL,
    configuration JSONB,
    status VARCHAR(20) NOT NULL,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tests_status ON tests(status);
CREATE INDEX idx_tests_created_at ON tests(created_at);

-- strategy_results table
CREATE TABLE strategy_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_id UUID NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    strategy_name VARCHAR(50) NOT NULL,
    answer TEXT,
    retrieved_chunks JSONB,
    metrics JSONB,
    execution_time REAL,
    token_usage JSONB,
    cost REAL,
    status VARCHAR(20) NOT NULL,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_strategy_results_test_id ON strategy_results(test_id);
CREATE INDEX idx_strategy_results_strategy ON strategy_results(strategy_name);

-- ground_truth table
CREATE TABLE ground_truth (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question TEXT NOT NULL,
    expected_answer TEXT NOT NULL,
    source_documents UUID[],
    difficulty VARCHAR(20),
    category VARCHAR(50),
    tags TEXT[],
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ground_truth_category ON ground_truth(category);
CREATE INDEX idx_ground_truth_difficulty ON ground_truth(difficulty);

-- evaluations table
CREATE TABLE evaluations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    strategy_result_id UUID NOT NULL REFERENCES strategy_results(id) ON DELETE CASCADE,
    ground_truth_id UUID REFERENCES ground_truth(id),
    metrics JSONB NOT NULL,
    is_correct BOOLEAN,
    manual_score INTEGER CHECK (manual_score >= 1 AND manual_score <= 5),
    evaluator_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_evaluations_strategy_result ON evaluations(strategy_result_id);
CREATE INDEX idx_evaluations_ground_truth ON evaluations(ground_truth_id);
```

### Appendix E: API Response Examples

**Single Test Response:**
```json
{
  "test_id": "550e8400-e29b-41d4-a716-446655440000",
  "query": "What was Tesla's Q3 2024 revenue?",
  "status": "completed",
  "started_at": "2024-02-26T10:00:00Z",
  "completed_at": "2024-02-26T10:00:25Z",
  "execution_time": 25.3,
  "results": [
    {
      "strategy": "naive_rag",
      "answer": "Tesla reported total revenues of $25.2 billion in Q3 2024, representing an 8% increase year-over-year.",
      "metrics": {
        "faithfulness": 0.95,
        "answer_relevancy": 0.92,
        "context_recall": 0.90,
        "context_precision": 0.88,
        "hallucination_rate": 0.02
      },
      "performance": {
        "execution_time": 1.2,
        "token_usage": {
          "input": 1500,
          "output": 50,
          "total": 1550
        },
        "cost": 0.02
      },
      "retrieved_chunks": [
        {
          "chunk_id": "chunk-001",
          "document_id": "doc-123",
          "score": 0.91,
          "text": "Total revenues were $25,182 million in the three months ended September 30, 2024, compared to $23,350 million in the same period in 2023, an increase of 8%.",
          "metadata": {
            "section": "Consolidated Statements of Operations",
            "page": 3
          }
        },
        {
          "chunk_id": "chunk-002",
          "document_id": "doc-123",
          "score": 0.87,
          "text": "Automotive revenues increased to $20,016 million, up 7% from $18,582 million in Q3 2023.",
          "metadata": {
            "section": "Revenue Breakdown",
            "page": 5
          }
        }
      ],
      "status": "success"
    },
    {
      "strategy": "hybrid_search",
      "answer": "Tesla's Q3 2024 revenue was $25.2 billion, an 8% year-over-year increase. Automotive revenue contributed $20.0 billion (up 7%), while Energy generation and storage revenue reached $2.4 billion (up 52%).",
      "metrics": {
        "faithfulness": 0.97,
        "answer_relevancy": 0.94,
        "context_recall": 0.95,
        "context_precision": 0.92,
        "hallucination_rate": 0.0
      },
      "performance": {
        "execution_time": 1.8,
        "token_usage": {
          "input": 2100,
          "output": 75,
          "total": 2175
        },
        "cost": 0.03
      },
      "retrieved_chunks": [
        {
          "chunk_id": "chunk-001",
          "document_id": "doc-123",
          "score": 0.93,
          "text": "Total revenues were $25,182 million...",
          "metadata": {
            "retrieval_method": "vector",
            "rank": 1
          }
        },
        {
          "chunk_id": "chunk-003",
          "document_id": "doc-123",
          "score": 0.89,
          "text": "Energy generation and storage revenues increased to $2,376 million...",
          "metadata": {
            "retrieval_method": "bm25",
            "rank": 2
          }
        }
      ],
      "status": "success"
    }
  ],
  "comparison": {
    "best_strategy": {
      "name": "hybrid_search",
      "reason": "Highest faithfulness (0.97) and answer relevancy (0.94)"
    },
    "fastest_strategy": {
      "name": "naive_rag",
      "execution_time": 1.2
    },
    "most_cost_effective": {
      "name": "naive_rag",
      "cost": 0.02
    }
  }
}
```

---

## Document Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-26 | Technical Team | Initial BRD creation |

---

## Approval Signatures

| Role | Name | Signature | Date |
|------|------|-----------|------|
| Product Owner | | | |
| Technical Lead | | | |
| Stakeholder | | | |

---

**End of Document**