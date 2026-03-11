# Multi-Query RAG

## What It Is

Multi-Query RAG uses an LLM to generate **multiple reformulations** of the user's question, retrieves for each variation independently, then fuses all results using Reciprocal Rank Fusion (RRF). This overcomes the fundamental limitation that a single query phrasing may miss relevant documents expressed differently.

## What Problem It Solves

A single query embedding captures one perspective on the user's information need. But relevant documents may use entirely different vocabulary. "What are the company's debt obligations?" might miss chunks about "long-term liabilities," "credit facility covenants," or "outstanding bonds."

Multi-Query generates these alternative phrasings automatically, casting a wider semantic net. If any variation retrieves a relevant chunk, RRF fusion surfaces it in the final results.

## Pipeline

```
Query: "What are the company's debt obligations?"
  │
  ▼
┌──────────────────────┐
│  LLM: Generate        │
│  2 Query Variations   │
│  (temperature = 0.7)  │
└──────────┬───────────┘
           │
  ┌────────┼─────────────────┐
  ▼        ▼                 ▼
Original  Variation 1       Variation 2
"debt     "outstanding      "credit facility
 oblig."   liabilities"      and borrowings"
  │        │                 │
  ▼        ▼                 ▼
┌──────┐ ┌──────┐         ┌──────┐
│Search│ │Search│         │Search│
│top 10│ │top 10│         │top 10│
└──┬───┘ └──┬───┘         └──┬───┘
   │        │                │
   └────────┼────────────────┘
            ▼
   ┌────────────────┐
   │ RRF Fusion     │
   │  (k = 60)      │
   └───────┬────────┘
           ▼
   ┌────────────────┐
   │  Top 5 Fused   │
   └───────┬────────┘
           ▼
   ┌────────────────┐
   │  LLM Generate  │
   └───────┬────────┘
           ▼
         Answer
```

## How It Works

### Step 1: Query Variation Generation

The original query is sent to the LLM with a high temperature (0.7) to encourage diverse reformulations. The prompt instructs the model to generate alternative versions that capture the same information need from different angles.

RAGSmith generates 2 variations by default, resulting in 3 total queries (original + 2 variations).

### Step 2: Parallel Retrieval

All 3 queries are embedded and searched simultaneously via `asyncio.gather()`. Each query returns up to 10 results, giving a pool of up to 30 candidates (with overlap).

### Step 3: RRF Fusion

The same Reciprocal Rank Fusion algorithm used in Hybrid Search combines the 3 ranked lists:

```
RRF_score(d) = Σ  1 / (60 + rank_i(d))
```

Documents retrieved by multiple query variations receive boosted scores. A chunk ranked #1 by two variations and absent from the third still gets a strong combined score.

### Step 4: Final Selection and Generation

The top 5 fused results are passed to the LLM for answer generation, along with the original user query.

## Key Algorithms

### Query Variation Prompt

The prompt instructs the LLM to generate alternative phrasings:

```
Generate {N} alternative versions of this question that capture
the same information need but use different wording and perspective.
Do not number them. One per line.

Original: {query}
```

The high temperature (0.7) ensures diversity while maintaining coherence.

### Why RRF Again?

Just like in Hybrid Search, RRF is ideal here because different query variations produce results with incomparable scores. A chunk scoring 0.95 for variation 1 and 0.87 for variation 2 doesn't mean the first match is better — the variations target different aspects. RRF ignores raw scores and works purely with ranks.

## When to Use

- For **complex or ambiguous queries** that can be interpreted multiple ways
- When users ask questions using **informal language** that differs from document terminology
- For **broad research questions** like "Tell me about the company's financial health"
- When single-query retrieval **consistently misses** relevant information

## When NOT to Use

- For **specific factual questions** with clear terminology ("What was Q3 2024 revenue?")
- When **latency is critical** — adds LLM call for variation generation + 3x retrieval
- When **cost is a concern** — 2x LLM calls (variation generation + answer generation)

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | High (~12-15s) | LLM variation generation + 3 parallel retrievals |
| Accuracy | High | Overcomes vocabulary mismatch, broader recall |
| Cost | High (2x) | Extra LLM call for variations |
| Complexity | Medium | Query parsing, parallel retrieval, RRF fusion |

## RAGSmith Implementation

RAGSmith's Multi-Query lives in `backend/app/strategies/multi_query.py` as `MultiQueryRAGStrategy`.

**Key configuration:**

- `num_variations: 2` — query reformulations to generate
- `per_variation_top_k: 10` — results per query
- `final_top_k: 5` — after RRF fusion
- `rrf_k: 60` — smoothing constant
- `cost_multiplier: 2.0` — extra LLM call

**Parallel retrieval:**

```python
all_queries = [original_query] + variations
search_tasks = [self._search_single(q) for q in all_queries]
all_results = await asyncio.gather(*search_tasks)
fused = reciprocal_rank_fusion(all_results, k=self.rrf_k)
```

**Debug info for UI:**

The strategy tracks metadata that's displayed in RAGSmith's ResultCard:

```python
debug_info = {
    "query_variations": all_queries,
    "results_per_variation": [len(r) for r in all_results],
    "total_unique_after_fusion": len(fused),
}
```

This lets you see exactly what variations were generated and how many results each contributed — invaluable for understanding why certain chunks were retrieved.
