# RAGSmith Implementation Plan

## Progress Tracker

### Phase Overview

| Phase | Name | Status | Strategies | UX Milestone |
|-------|------|--------|------------|--------------|
| 1 | Foundation & First Strategy | COMPLETE | Naive RAG | Query input + results |
| 2 | Evaluation & Hybrid Search | COMPLETE | Hybrid Search | Strategy comparison |
| 3 | Retrieval Enhancement | COMPLETE | Semantic, Parent Doc, Reranking, Multi-Query | Chunk visualization |
| 4 | Self-Corrective Strategies | Not Started | Self-RAG, CRAG | Iteration timeline |
| 5 | Hierarchical Strategies | Not Started | RAPTOR, HyDE | Tree visualization |
| 6 | Graph & Agentic | Not Started | GraphRAG, Agentic RAG | Agent flow |
| 7 | Dashboard & Analytics | Not Started | - | Full dashboard |
| 8 | Configuration & Polish | Not Started | - | Configuration UI |

### Detailed Task Tracker

#### Phase 1: Foundation & First Strategy
| Task | Status | Notes |
|------|--------|-------|
| 1.1 Backend scaffolding (FastAPI) | Done | app/, models, schemas, routes, services |
| 1.2 Frontend scaffolding (React+Vite) | Done | Tailwind, shadcn patterns, routing |
| 1.3 Docker Compose (PG, Qdrant, Redis, Neo4j) | Done | All 4 services configured |
| 1.4 PostgreSQL schema + Alembic | Done | Documents, Chunks, Tests, Results |
| 1.5 SEC EDGAR downloader script | Done | scripts/download_sec_filings.py |
| 1.6 Document ingestion pipeline | Done | services/ingestion.py + sec_parser.py |
| 1.7 Fixed-size chunking | Done | services/chunking.py (4 strategies) |
| 1.8 Embedding service | Done | OpenAI text-embedding-3-small |
| 1.9 Naive RAG strategy | Done | BaseRAGStrategy + NaiveRAG |
| 1.10 Basic test API endpoints | Done | /tests/single, /strategies |
| 1.11 QueryInput component | Done | |
| 1.12 ResultCard component | Done | With expandable chunks |
| 1.13 Test page (/test) | Done | Full UI ready |

#### Phase 2: Evaluation & Hybrid Search
| Task | Status | Notes |
|------|--------|-------|
| 2.1 Evaluation metrics (P@K, R@K, MRR, NDCG) | Done | services/evaluation.py |
| 2.2 Faithfulness metric (LLM judge) | Done | LLM-as-judge pattern |
| 2.3 Ground truth schema | Done | Already in models/test.py |
| 2.4 BM25 indexing | Done | services/bm25.py |
| 2.5 Hybrid Search RAG (RRF fusion) | Done | strategies/hybrid.py with RRF |
| 2.6 Parallel strategy execution | Done | orchestrator with progress callback |
| 2.7 WebSocket real-time updates | Done | api/websocket.py, /ws/tests |
| 2.8 StrategySelector component | Done | Updated categories |
| 2.9 ComparisonGrid component | Done | Side-by-side results |
| 2.10 Compare page (/compare) | Done | Full comparison UI |

#### Phase 3: Retrieval Enhancement
| Task | Status | Notes |
|------|--------|-------|
| 3.1 Semantic Chunking RAG | Done | Re-embeds top-20 → cosine groups → top-5 merged chunks |
| 3.2 Parent Document Retrieval | Done | 128-tok children → Qdrant, 512-tok parents → PG; requires ingest_hierarchical.py |
| 3.3 Reranking RAG (cross-encoder) | Done | cross-encoder/ms-marco-MiniLM-L-6-v2, singleton, ~80MB on first call |
| 3.4 Multi-Query RAG | Done | LLM generates 2 variations → 3 parallel retrieves → RRF fusion |
| 3.5 ChunkTree visualization | Done | Collapsible parent-child tree in ResultCard for parent_document |
| 3.6 ChunkHighlighter component | Done | Score bars, rerank original/reranked comparison, group indicators |

#### Phase 4: Self-Corrective Strategies
| Task | Status | Notes |
|------|--------|-------|
| 4.1 Self-RAG (deep dive) | Not Started | |
| 4.2 CRAG (deep dive) | Not Started | |
| 4.3 IterationTimeline component | Not Started | |
| 4.4 DecisionTree visualization | Not Started | |

#### Phase 5: Hierarchical Strategies
| Task | Status | Notes |
|------|--------|-------|
| 5.1 RAPTOR tree building (deep dive) | Not Started | |
| 5.2 RAPTOR retrieval | Not Started | |
| 5.3 HyDE implementation | Not Started | |
| 5.4 RaptorTree visualization | Not Started | |
| 5.5 HypotheticalPreview component | Not Started | |

#### Phase 6: Graph & Agentic
| Task | Status | Notes |
|------|--------|-------|
| 6.1 Entity extraction pipeline | Not Started | |
| 6.2 Relationship extraction | Not Started | |
| 6.3 Neo4j graph builder | Not Started | |
| 6.4 GraphRAG strategy (deep dive) | Not Started | |
| 6.5 Agentic RAG with LangGraph (deep dive) | Not Started | |
| 6.6 AgentFlow visualization | Not Started | |
| 6.7 PlanViewer component | Not Started | |

#### Phase 7: Dashboard & Analytics
| Task | Status | Notes |
|------|--------|-------|
| 7.1 Dashboard page | Not Started | |
| 7.2 DatasetOverview component | Not Started | |
| 7.3 RecentTests component | Not Started | |
| 7.4 Analytics page | Not Started | |
| 7.5 Recharts integration | Not Started | |
| 7.6 Batch testing backend (Celery) | Not Started | |
| 7.7 BatchRunner component | Not Started | |
| 7.8 Export functionality (CSV, JSON) | Not Started | |

#### Phase 8: Configuration & Polish
| Task | Status | Notes |
|------|--------|-------|
| 8.1 Configuration panel | Not Started | |
| 8.2 Ground truth management UI | Not Started | |
| 8.3 API rate limit handling | Not Started | |
| 8.4 Redis caching | Not Started | |
| 8.5 Backend tests (80% coverage) | Not Started | |
| 8.6 Frontend tests | Not Started | |
| 8.7 E2E tests (Playwright) | Not Started | |

---

## Overview

A phased approach to building RAGSmith with emphasis on:
- **Incremental learning**: Build each RAG strategy step-by-step
- **Early UX testing**: UI components available as features are built
- **Vertical slices**: Each phase delivers testable end-to-end functionality

---

## Phase 1: Foundation & First Strategy (Vertical Slice)
**Goal**: Working Naive RAG with minimal UI to test end-to-end flow

### 1.1 Project Scaffolding
**Backend**
- FastAPI project structure with proper module organization
- Pydantic models and settings management
- Async database connections setup (PostgreSQL + Qdrant)
- Basic logging and error handling

**Frontend**
- Vite + React + TypeScript setup
- Tailwind CSS + shadcn/ui component library
- Zustand store setup
- React Query configuration
- Basic routing (react-router-dom)

**Infrastructure**
- `docker-compose.yml` with PostgreSQL, Qdrant, Redis, Neo4j
- Environment configuration (.env.example)
- Makefile for common commands

**Files to create**:
```
backend/
  app/
    __init__.py
    main.py
    config.py
    database.py
    models/
    schemas/
    api/routes/
    strategies/
    services/
frontend/
  src/
    components/
    pages/
    stores/
    hooks/
    lib/
    types/
```

### 1.2 Data Layer
- PostgreSQL schema with Alembic migrations
  - `documents` table (company, ticker, CIK, filing_type, date, etc.)
  - `chunks` table (text, tokens, metadata, parent_id)
  - `tests` table (query, strategies, status, config)
  - `strategy_results` table (answer, chunks, metrics, time, cost)
- Qdrant collection setup (one collection per embedding model)
- Redis connection for caching

### 1.3 SEC Filing Download & Ingestion Pipeline

**SEC EDGAR Download** (separate script, run once):
- Download filings for 20 companies (2023-2025)
- Use SEC EDGAR API with proper User-Agent header
- Rate limit: 10 requests/second
- Store raw HTML in `data/raw/{ticker}/{accession_number}/`
- ~140 filings total (~5-10GB raw)

**Ingestion Pipeline**:
- SEC filing parser (HTML -> clean text, section extraction)
- Fixed-size chunking (512 tokens, 50 overlap)
- Embedding generation (OpenAI text-embedding-3-small)
- Qdrant insertion with metadata
- Batch processing with progress tracking

**API endpoints**:
- `POST /api/documents/ingest` - Ingest documents from local storage
- `GET /api/documents` - List documents with filters
- `GET /api/documents/{id}` - Get document details

### 1.4 Strategy #1: Naive RAG (Foundation Strategy)
**Learning goals**: Understand basic RAG pipeline

**Implementation**:
```python
class NaiveRAGStrategy(BaseRAGStrategy):
    async def retrieve(self, query: str) -> List[RetrievalResult]:
        # 1. Embed query
        # 2. Vector search in Qdrant (top-K)
        # 3. Return chunks with scores

    async def generate(self, query: str, context: List[RetrievalResult]) -> str:
        # 1. Build prompt with context
        # 2. Call LLM (OpenAI/Anthropic)
        # 3. Return answer
```

**Parameters**:
- `top_k`: 5
- `similarity_threshold`: 0.7
- `embedding_model`: text-embedding-3-small
- `llm_model`: gpt-4-turbo

### 1.5 Strategy Orchestrator (Basic)
- Execute single strategy
- Collect timing metrics
- Error handling with timeouts

**API endpoints**:
- `POST /api/tests/single` - Run single query test
- `GET /api/tests/{id}` - Get test results

### 1.6 UX: Minimal Testing Interface
**Components**:
- `QueryInput` - Textarea with submit button
- `ResultCard` - Display answer, latency, retrieved chunks
- `ChunkViewer` - Show retrieved chunks with scores

**Page**: `/test` - Single query testing
- Enter query
- Run Naive RAG
- See results with timing

**Verification**: Can run a query and see answer with retrieved chunks

---

## Phase 2: Evaluation Framework & Hybrid Search

### 2.1 Evaluation Engine
**Metrics implementation**:
- **Retrieval**: Precision@K, Recall@K, MRR, NDCG
- **Generation**: Faithfulness (LLM-as-judge), Answer Relevancy
- **Performance**: Latency, token usage, cost calculation

**Ground truth schema**:
- `ground_truth` table (question, expected_answer, source_docs, difficulty, category)

### 2.2 Strategy #2: Hybrid Search RAG
**Learning goals**: BM25 + Vector fusion, understand RRF

**Implementation**:
- BM25 indexing (rank-bm25 library)
- Parallel search: BM25 + Vector
- Reciprocal Rank Fusion (NOT linear combination!)
  ```
  RRF_score = sum(1 / (k + rank_i))  # k=60 default
  ```

**Parameters**:
- `vector_top_k`: 10
- `bm25_top_k`: 10
- `final_top_k`: 5
- `rrf_rank_constant`: 60

### 2.3 UX: Strategy Comparison View
**Components**:
- `StrategySelector` - Checkboxes to select strategies
- `ComparisonGrid` - Side-by-side results
- `MetricsBadge` - Visual metric indicators
- `RunButton` - Execute with loading state

**Page**: `/compare` - Strategy comparison
- Select Naive and/or Hybrid
- Run same query on both
- Compare results side-by-side

### 2.4 Parallel Strategy Execution
- `asyncio.gather()` for concurrent execution
- Independent timeouts per strategy (60s max)
- Progress tracking via status field

### 2.5 WebSocket for Real-time Updates
- Connection handling
- Events: `test.started`, `strategy.complete`, `test.complete`, `test.error`
- Frontend hook: `useTestProgress`

**Verification**: Run 2 strategies in parallel, see real-time progress, compare results

---

## Phase 3: Retrieval Enhancement Strategies

### 3.1 Strategy #3: Semantic Chunking RAG
**Learning goals**: Intelligent document segmentation

**Implementation**:
- Sentence tokenization (spaCy)
- Sentence embeddings for similarity
- Group sentences until similarity drops below threshold
- Re-embed semantic chunks

**New chunking service**:
```python
class SemanticChunker:
    def chunk(self, text: str, threshold: float = 0.75) -> List[Chunk]
```

### 3.2 Strategy #4: Parent Document Retrieval
**Learning goals**: Multi-granularity retrieval

**Implementation**:
- Small chunks (128 tokens) for retrieval precision
- Large parent chunks (512 tokens) for context
- Child-parent mapping in chunk metadata
- Retrieve small -> expand to parent -> deduplicate

**Schema update**:
- Add `parent_chunk_id` to chunks table

### 3.3 UX: Chunk Visualization
**Components**:
- `ChunkTree` - Visualize parent-child relationships
- `ChunkHighlighter` - Show which small chunks matched
- `ContextExpansion` - Show expanded parent context

**Page update**: `/compare` - Add chunk visualization toggle

### 3.4 Strategy #5: Reranking RAG
**Learning goals**: Two-stage retrieval, cross-encoders

**Implementation**:
- Initial retrieval: top-20 via vector search
- Cross-encoder reranking (ms-marco-MiniLM)
- Select final top-5

**New service**:
```python
class CrossEncoderReranker:
    async def rerank(self, query: str, chunks: List[Chunk]) -> List[Chunk]
```

### 3.5 Strategy #6: Multi-Query RAG
**Learning goals**: Query expansion, deduplication

**Implementation**:
- LLM generates 3-5 query variations
- Parallel retrieval for each variation
- Deduplicate based on chunk similarity (>0.95)
- Combine and rerank

**Verification**: Run all 6 strategies, see metrics comparison

---

## Phase 4: Self-Corrective Strategies

### 4.1 Strategy #7: Self-RAG
**Learning goals**: Reflection and iterative refinement

**Implementation**:
- Retrieve -> Check relevance (LLM judge)
- Generate -> Self-critique
- If low quality: re-retrieve with refined query
- Max 3 iterations

**Special prompts**:
- Relevance evaluation prompt
- Quality assessment prompt
- Query refinement prompt

### 4.2 Strategy #8: Corrective RAG (CRAG)
**Learning goals**: Retrieval quality assessment

**Implementation**:
- Evaluate retrieved docs (cross-encoder)
- Classify: Correct (>0.8) / Ambiguous / Incorrect (<0.3)
- Actions:
  - Correct -> Use docs
  - Incorrect -> Discard, re-retrieve with different strategy
  - Ambiguous -> Strip irrelevant sentences

### 4.3 UX: Iteration Visualization
**Components**:
- `IterationTimeline` - Show each retrieval/generation cycle
- `DecisionTree` - Visualize Self-RAG/CRAG decisions
- `QualityGauge` - Show quality scores at each step

**Page update**: `/compare` - Expandable iteration details

**Verification**: See Self-RAG iterate and improve, CRAG correct retrievals

---

## Phase 5: Hierarchical Strategies

### 5.1 Strategy #9: RAPTOR (Hierarchical Summarization)
**Learning goals**: Tree-based retrieval, clustering

**Implementation**:
- Leaf nodes: Document chunks
- Cluster chunks (Gaussian Mixture Model)
- Summarize each cluster -> Parent nodes
- Repeat for 2-3 levels
- Store tree structure
- Retrieval: Query all levels or tree traversal

**Dependencies**:
- UMAP for dimensionality reduction
- sklearn GMM for clustering

**New tables**:
- `raptor_nodes` (level, summary, children_ids)

### 5.2 Strategy #10: HyDE
**Learning goals**: Hypothetical document generation

**Implementation**:
- Generate hypothetical answer (LLM)
- Embed hypothetical answer
- Retrieve similar real documents
- Generate final answer with real docs

**Cost note**: 2x LLM calls (hypothesis + final)

### 5.3 UX: Tree Visualization
**Components**:
- `RaptorTree` - Interactive tree visualization
- `LevelSelector` - Show nodes at each level
- `HypotheticalPreview` - Show HyDE hypothetical answer

**Verification**: Visualize RAPTOR tree, see HyDE hypothesis

---

## Phase 6: Graph & Agentic Strategies

### 6.1 Neo4j Integration (Already in docker-compose from Phase 1)
- Entity extraction pipeline (spaCy NER)
- Relationship extraction (LLM)
- Graph schema: Company, Person, Money, Date, Metric

### 6.2 Strategy #11: GraphRAG
**Learning goals**: Knowledge graphs, Cypher queries

**Implementation**:
- Extract entities and relationships from docs
- Build knowledge graph in Neo4j
- Query -> Entity extraction
- Graph traversal or hybrid (graph + vector)
- LLM generation with graph context

**Deep dive strategy**: Will include research paper references and detailed entity/relationship extraction explanations

### 6.3 Strategy #12: Agentic RAG
**Learning goals**: Multi-agent systems, tool use

**Implementation**:
- Planner Agent: Decompose query into steps
- Retriever Agent: Choose and execute retrieval strategy
- Validator Agent: Check answer quality
- Synthesizer Agent: Combine results

**Framework**: LangGraph for agent orchestration

### 6.4 UX: Agent Visualization
**Components**:
- `AgentFlow` - Show agent communication
- `ToolHistory` - Track tool invocations
- `PlanViewer` - Show agent's plan

**Verification**: Watch agentic RAG reason through complex query

---

## Phase 7: Dashboard & Analytics

### 7.1 Dashboard Page
**Components**:
- `DatasetOverview` - Document count, companies, date range
- `RecentTests` - Last 10 test runs
- `QuickQuery` - Run query from dashboard
- `PerformanceSummary` - Strategy win rates

### 7.2 Analytics Page
**Charts** (Recharts):
- Line chart: Performance trends over time
- Bar chart: Strategy comparison by metric
- Scatter plot: Latency vs accuracy
- Radar chart: Multi-metric comparison

**Filters**:
- Date range
- Strategies
- Companies

### 7.3 Batch Testing
**Components**:
- `QueryList` - Manage test queries
- `GroundTruthEditor` - Add expected answers
- `BatchRunner` - Start/pause/stop controls
- `ProgressTracker` - Real-time progress

**Backend**:
- Celery task for batch execution
- Progress updates via Redis + WebSocket

### 7.4 Export Functionality
- CSV export for results
- JSON export for raw data
- PDF report generation (optional)

**Verification**: Run batch test, see analytics charts, export results

---

## Phase 8: Configuration & Polish

### 8.1 Configuration Panel
**Sections**:
- LLM providers (API keys, model selection)
- Vector DB settings
- Strategy parameters (per-strategy config)
- Evaluation thresholds

### 8.2 Ground Truth Management
**UI**:
- CRUD for ground truth queries
- Bulk import from CSV
- Difficulty tagging
- Category organization

### 8.3 Error Handling & Resilience
- API rate limit handling (exponential backoff)
- Strategy timeouts (60s)
- Graceful degradation if strategy fails
- Clear error messages

### 8.4 Performance Optimization
- Redis caching for embeddings
- LLM response caching (optional)
- React virtualization for long lists
- Code splitting and lazy loading

### 8.5 Testing
- Backend: pytest with 80% coverage
- Frontend: Jest + React Testing Library
- E2E: Playwright for critical flows

---

## Strategy Build Order (Learning Path)

| Order | Strategy | Key Concepts | Learning Mode |
|-------|----------|--------------|---------------|
| 1 | Naive RAG | Basic pipeline: embed -> retrieve -> generate | Practical |
| 2 | Hybrid Search | BM25, RRF fusion, score combination | Practical |
| 3 | Semantic Chunking | Intelligent segmentation, sentence embeddings | Practical |
| 4 | Parent Document | Multi-granularity, child-parent mapping | Practical |
| 5 | Reranking | Cross-encoders, two-stage retrieval | Practical |
| 6 | Multi-Query | Query expansion, deduplication | Practical |
| 7 | Self-RAG | Reflection, iterative refinement | **Deep Dive** |
| 8 | CRAG | Quality assessment, conditional actions | **Deep Dive** |
| 9 | RAPTOR | Clustering, hierarchical summarization | **Deep Dive** |
| 10 | HyDE | Hypothetical generation, query transformation | Practical |
| 11 | GraphRAG | Knowledge graphs, entity extraction | **Deep Dive** |
| 12 | Agentic RAG | Multi-agent, planning, tool use | **Deep Dive** |

---

## UX Milestones (Early Testing Points)

| Phase | UX Available | What You Can Test |
|-------|--------------|-------------------|
| 1 | Query input + results | Single Naive RAG query |
| 2 | Strategy comparison | Compare Naive vs Hybrid |
| 3 | Chunk visualization | See retrieval details for 6 strategies |
| 4 | Iteration timeline | Watch self-correction in action |
| 5 | Tree visualization | Explore RAPTOR hierarchy |
| 6 | Agent flow | Debug agentic reasoning |
| 7 | Full dashboard | Run batch tests, view analytics |
| 8 | Configuration UI | Tune all parameters |

---

## Key Files to Implement

### Backend Core
- `app/strategies/base.py` - BaseRAGStrategy abstract class
- `app/strategies/registry.py` - Strategy factory
- `app/strategies/naive.py` -> ... -> `app/strategies/agentic.py`
- `app/services/embedding.py` - Embedding service
- `app/services/llm.py` - LLM abstraction
- `app/services/evaluation.py` - Metrics calculation
- `app/api/routes/tests.py` - Test execution endpoints
- `app/api/routes/strategies.py` - Strategy config endpoints

### Frontend Core
- `src/pages/TestPage.tsx` - Single query testing
- `src/pages/ComparePage.tsx` - Strategy comparison
- `src/pages/DashboardPage.tsx` - Overview
- `src/pages/AnalyticsPage.tsx` - Charts and trends
- `src/components/QueryInput.tsx`
- `src/components/ResultCard.tsx`
- `src/components/StrategySelector.tsx`
- `src/stores/testStore.ts` - Test state
- `src/hooks/useTestProgress.ts` - WebSocket hook

---

## Verification Strategy

After each phase:
1. **Run manual test**: Execute query through UI
2. **Check metrics**: Verify latency and accuracy targets
3. **Inspect data**: Query DB to confirm storage
4. **Review logs**: Check for errors or warnings

---

## Decisions Made

1. **Qdrant collections**: Single collection per embedding model (strategies share embeddings)

2. **Neo4j**: Include from start in docker-compose, build GraphRAG fully

3. **Test data**: Real SEC filings from top 20 S&P 500 companies

4. **Learning approach**: Hybrid mode
   - **Deep dive** (with research paper references, detailed explanations):
     - Self-RAG, CRAG, RAPTOR, GraphRAG, Agentic RAG
   - **Practical** (working code with concise comments):
     - Naive, Hybrid, Semantic Chunking, Parent Document, Reranking, Multi-Query, HyDE

---

## Top 20 Companies for Initial Dataset

**Technology**: Apple (AAPL), Microsoft (MSFT), Google (GOOGL), Amazon (AMZN), Meta (META), NVIDIA (NVDA)
**Finance**: JPMorgan (JPM), Berkshire (BRK), Visa (V), Mastercard (MA)
**Healthcare**: UnitedHealth (UNH), Johnson & Johnson (JNJ), Pfizer (PFE)
**Consumer**: Walmart (WMT), Procter & Gamble (PG), Coca-Cola (KO)
**Industrial**: ExxonMobil (XOM), Chevron (CVX), Tesla (TSLA), Home Depot (HD)

**Filings to download**: Last 3 years (2023-2025) of 10-K and 10-Q = ~140 filings

---

## Next Steps

Ready to begin **Phase 1: Foundation & First Strategy**. This will establish the project structure and deliver a working end-to-end Naive RAG implementation with minimal UI.
