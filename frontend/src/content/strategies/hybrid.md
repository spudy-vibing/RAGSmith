# Hybrid Search RAG

## What It Is

Hybrid Search combines two fundamentally different retrieval methods — **vector similarity search** (semantic) and **BM25 keyword search** (lexical) — and fuses their rankings using Reciprocal Rank Fusion (RRF). This captures both the semantic meaning of queries and exact keyword matches that pure vector search can miss.

## What Problem It Solves

Vector search excels at understanding meaning ("What are the company's growth prospects?" matches text about "revenue expansion") but can miss exact terms. BM25 excels at finding specific keywords ("EBITDA margin 2024") but misses paraphrases. Hybrid search gets the best of both worlds.

Consider: a query for "Section 302 certification" — vector search might return vaguely related governance text, while BM25 will find the exact section. Conversely, "How risky is this investment?" benefits from vector search understanding that "risk factors" and "material uncertainties" are semantically related.

## Pipeline

```
Query
  │
  ├──────────────────────┐
  ▼                      ▼
┌──────────────┐  ┌──────────────┐
│ Embed Query  │  │ BM25 Keyword │
│ Vector Search│  │    Search    │
│  (top 10)    │  │   (top 10)  │
└──────┬───────┘  └──────┬───────┘
       │                 │
       └────────┬────────┘
                ▼
       ┌────────────────┐
       │ Reciprocal Rank│
       │    Fusion      │
       │   (k = 60)     │
       └───────┬────────┘
               ▼
       ┌────────────────┐
       │  Top 5 Fused   │
       │    Results     │
       └───────┬────────┘
               ▼
       ┌────────────────┐
       │  LLM Generate  │
       └───────┬────────┘
               ▼
             Answer
```

## How It Works

### Step 1: Parallel Retrieval

Both searches execute simultaneously via `asyncio.gather()`:

- **Vector search**: Embeds the query and finds the 10 most semantically similar chunks in Qdrant
- **BM25 search**: Tokenizes the query and scores all chunks using term frequency / inverse document frequency

### Step 2: Reciprocal Rank Fusion (RRF)

RRF combines ranked lists without requiring score normalization. For each document appearing in any result list:

```
RRF_score(d) = Σ  1 / (k + rank_i(d))
```

Where `k=60` is a smoothing constant and `rank_i(d)` is the document's position in the i-th result list. Documents not present in a list are ignored (not penalized).

### Step 3: Final Selection

The fused results are sorted by RRF score and the top 5 are passed to the LLM.

## Key Algorithms

### Why RRF Over Linear Combination?

Linear combination (`α * vector_score + (1-α) * bm25_score`) requires scores to be on comparable scales. But vector cosine similarities range from 0-1 while BM25 scores are unbounded and vary with corpus statistics. Choosing `α` correctly is nearly impossible without extensive tuning per dataset.

RRF avoids this entirely by working with **ranks** instead of scores. A document ranked #1 by vector search and #3 by BM25 gets a high fused score regardless of the raw scores. This makes RRF:

- **Scale-invariant**: No normalization needed
- **Robust**: Works across different corpora without tuning
- **Simple**: Single parameter (k=60 is a well-studied default)

### BM25 (Best Matching 25)

A probabilistic keyword matching algorithm that improves on raw TF-IDF:

- **Term frequency saturation**: Diminishing returns for repeated terms
- **Document length normalization**: Short documents aren't unfairly penalized
- Parameters: `k1=1.5` (term frequency saturation), `b=0.75` (length normalization)

## When to Use

- When queries mix **semantic intent** with **specific terminology** (common in SEC filings)
- When your corpus contains **domain-specific terms** (ticker symbols, financial ratios, section numbers)
- As a **strong general-purpose default** — hard to beat for most use cases
- When you can't predict whether users will ask conceptual or factual questions

## When NOT to Use

- When latency is extremely critical (adds BM25 index build time on first use)
- When your corpus is very small (BM25 statistics become unreliable)
- When all queries are purely semantic with no keyword intent

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Low (~4-6s) | Parallel retrieval, but BM25 index build on first call |
| Accuracy | High | Best of keyword + semantic matching |
| Cost | Low (1x) | Same LLM cost as Naive, extra BM25 compute is negligible |
| Complexity | Low-Medium | RRF is simple; BM25 index management adds slight complexity |

## RAGSmith Implementation

RAGSmith's Hybrid Search lives in `backend/app/strategies/hybrid.py` as `HybridSearchRAGStrategy`.

**Key configuration:**

- `vector_top_k: 10` — candidates from vector search (pre-fusion)
- `bm25_top_k: 10` — candidates from BM25 search (pre-fusion)
- `final_top_k: 5` — results after fusion
- `rrf_k: 60` — RRF smoothing constant

**Parallel retrieval:**

```python
vector_results, bm25_results = await asyncio.gather(
    self._vector_search(query),
    self._bm25_search(query),
)
```

**RRF fusion:**

```python
from app.strategies.bm25 import reciprocal_rank_fusion

fused = reciprocal_rank_fusion(
    [vector_results, bm25_results],
    k=self.rrf_k,
)
return fused[:self.final_top_k]
```

The BM25 index is lazily built on first use from the vector store's chunk collection, then cached for subsequent queries.
