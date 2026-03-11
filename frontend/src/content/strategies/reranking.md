# Reranking RAG

## What It Is

Reranking RAG adds a **cross-encoder reranking step** after initial vector retrieval. While vector search uses bi-encoders (query and document embedded separately), a cross-encoder sees the query and document **together** as a single input, enabling much finer-grained relevance judgments.

## What Problem It Solves

Bi-encoder vector search is fast but approximate. The query and each document are embedded independently — the model never sees them together to judge relevance. This leads to false positives (chunks that are topically similar but don't actually answer the question) and false negatives (relevant chunks with different phrasing that score lower than they should).

Cross-encoders fix this by processing the query-document pair jointly, attending to their interaction. A chunk that contains "revenue increased 15%" will be scored higher for "What was the revenue growth rate?" even though the lexical overlap is low.

## Pipeline

```
Query
  │
  ▼
┌───────────────────┐
│  Vector Search     │  (top 20 candidates)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Cross-Encoder     │  (score each pair)
│  Reranking         │  (ms-marco-MiniLM-L-6-v2)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Top 5 Reranked    │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  LLM Generate      │
└────────┬──────────┘
         │
         ▼
       Answer
```

## How It Works

### Step 1: Broad Vector Retrieval

Retrieve 20 candidates from Qdrant (4x the final count) with a low threshold (0.0) to cast a wide net. The cross-encoder will handle precision.

### Step 2: Cross-Encoder Scoring

Each (query, chunk_text) pair is fed through the cross-encoder model. Unlike bi-encoders that produce embeddings, cross-encoders output a single relevance score.

The model architecture is:

```
[CLS] query text [SEP] document text [SEP]
              │
        Transformer
              │
         Linear Head
              │
       Relevance Score
```

The full attention mechanism means the model can learn patterns like "the query asks about X, and this passage specifically addresses X" — something impossible with separate embeddings.

### Step 3: Reranked Selection

The 20 candidates are re-sorted by their cross-encoder scores. The top 5 are passed to the LLM.

## Key Algorithms

### Bi-Encoder vs. Cross-Encoder

| Property | Bi-Encoder | Cross-Encoder |
|----------|-----------|---------------|
| Speed | Fast (pre-computed embeddings) | Slow (must run for each pair) |
| Quality | Good approximate matching | Excellent precise matching |
| Use case | Candidate retrieval (millions) | Reranking (10-100 candidates) |
| Architecture | Separate embedding per input | Joint encoding of pair |

The two-stage approach (bi-encoder retrieval → cross-encoder reranking) gets the best of both: speed from bi-encoders to narrow down candidates, precision from cross-encoders to select the best.

### ms-marco-MiniLM-L-6-v2

RAGSmith uses the `cross-encoder/ms-marco-MiniLM-L-6-v2` model (~80MB). It was trained on the MS MARCO passage ranking dataset and is one of the most popular reranking models due to its balance of quality and speed.

The model runs locally via the `sentence-transformers` library using `run_in_executor()` to avoid blocking the async event loop.

## When to Use

- When **retrieval precision** is more important than speed
- For **financial questions** where subtle relevance differences matter
- When you have **noisy retrieval** (many semi-relevant results) and need to find the best
- As a **drop-in quality boost** — it's one of the easiest upgrades to add

## When NOT to Use

- When latency is the top priority (cross-encoder adds 2-3 seconds)
- When your initial retrieval is already highly precise
- When running on hardware without enough RAM for the 80MB model

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Medium (~5-8s) | Cross-encoder scoring adds 2-3 seconds |
| Accuracy | High | Significantly better relevance than vector-only |
| Cost | Low (1.2x) | Cross-encoder runs locally, no API cost |
| Complexity | Low | Simple two-stage pipeline |

## RAGSmith Implementation

RAGSmith's Reranking lives in `backend/app/strategies/reranking.py` as `RerankingRAGStrategy`, with the reranker service in `backend/app/services/reranker.py`.

**Key configuration:**

- `initial_top_k: 20` — broad retrieval pool
- `final_top_k: 5` — after reranking
- `cost_multiplier: 1.2` — minimal extra cost (local model)

**Reranker service (singleton pattern):**

```python
class RerankerService:
    _instance = None
    _model = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def rerank(self, query, results, top_k):
        if self._model is None:
            self._model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        pairs = [(query, r.text) for r in results]
        scores = await asyncio.get_event_loop().run_in_executor(
            None, self._model.predict, pairs
        )
        # Sort by score, return top_k
```

The singleton pattern ensures the 80MB model is loaded only once and shared across all requests. The `run_in_executor()` call runs the CPU-intensive scoring in a thread pool, keeping the async event loop responsive.

**Context format:** Each chunk includes its reranking score:

```
--- Chunk 1 (rerank score: 0.94) ---
[chunk text]
```
