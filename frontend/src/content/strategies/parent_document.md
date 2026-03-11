# Parent Document RAG

## What It Is

Parent Document RAG uses a **dual-chunking strategy**: small, precise child chunks (128 tokens) are stored for accurate vector matching, while their larger parent chunks (512 tokens) provide rich context for generation. Search the children, return the parents — getting the best of both worlds.

## What Problem It Solves

There's a fundamental tension in chunk size selection:

- **Small chunks** (128 tokens): More precise vector matches — the embedding captures a focused topic. But they lack surrounding context, so the LLM may not have enough information to generate a complete answer.
- **Large chunks** (512 tokens): Richer context for generation. But their embeddings average over multiple topics, diluting the signal for any single query.

Parent Document resolves this by **decoupling the retrieval unit from the generation unit**. You search against small, focused chunks but feed the LLM the larger parent chunks that contain those matches plus their surrounding context.

## Pipeline

```
Query
  │
  ▼
┌──────────────────────┐
│  Embed Query          │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Search Child Chunks  │  (128-token, Qdrant)
│  (top 10)             │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Extract parent_ids   │  (from child metadata)
│  Deduplicate          │  (keep best child score per parent)
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Fetch Parent Chunks  │  (512-token, PostgreSQL)
│  (top 5)              │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  LLM Generate         │  (with parent context)
└──────────┬───────────┘
           │
           ▼
         Answer
```

## How It Works

### Step 1: Child Chunk Search

The query is embedded and searched against the hierarchical child collection in Qdrant. Children are 128-token chunks created by splitting each parent into 4 sub-chunks. Their small size means the embedding tightly represents a single concept.

### Step 2: Parent ID Extraction and Deduplication

Each child chunk carries a `parent_chunk_id` in its metadata. Multiple children may point to the same parent — for example, if a parent chunk about "revenue recognition" has 4 children, and 2 of them match the query, we only need the parent once.

Deduplication keeps the **best child score** per parent:

```python
parent_scores = {}
for child in child_results:
    parent_id = child.metadata["parent_chunk_id"]
    if parent_id not in parent_scores or child.score > parent_scores[parent_id]:
        parent_scores[parent_id] = child.score
```

### Step 3: Parent Chunk Retrieval

The deduplicated parent IDs are sorted by their best child score. The top 5 parent chunk texts are fetched from PostgreSQL (where the full 512-token text is stored).

### Step 4: Context-Rich Generation

The LLM receives the larger parent chunks as context, providing more surrounding information than the small children alone could offer.

## Key Algorithms

### Hierarchical Chunking

The ingestion pipeline (run via `scripts/ingest_hierarchical.py`) creates the two-tier structure:

1. **Parent chunks** (512 tokens): Created by splitting documents at natural boundaries
2. **Child chunks** (128 tokens): Created by splitting each parent into 4 pieces with overlap
3. Children are embedded and stored in a separate Qdrant collection
4. Parents are stored in PostgreSQL with their full text
5. Each child references its parent via `parent_chunk_id`

### Why Not Just Use Two Vector Collections?

Storing parents in PostgreSQL rather than Qdrant is intentional:

- We never search parents by vector similarity — they're only retrieved by ID
- PostgreSQL is better for ID-based lookups
- Keeps the Qdrant index lean (only children, which are the search targets)
- The `Chunk` model already has a `parent_chunk_id` foreign key

## When to Use

- When you need both **precise retrieval** and **rich context**
- For **long, structured documents** like 10-K filings where paragraphs often continue across chunk boundaries
- When answers require **surrounding context** (e.g., understanding which section a statement belongs to)
- As a **quality-focused alternative** to simply increasing chunk size

## When NOT to Use

- Before running `ingest_hierarchical.py` — the hierarchical collection must exist
- When chunk boundaries are already well-aligned with topics (section-level chunking)
- When latency is critical and a database roundtrip is too expensive

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Low-Medium (~4-8s) | Fast search + PostgreSQL fetch |
| Accuracy | High | Precise matching + rich context |
| Cost | Low (1x) | Same LLM cost, no extra API calls |
| Complexity | Medium | Requires hierarchical ingestion setup |

## RAGSmith Implementation

RAGSmith's Parent Document lives in `backend/app/strategies/parent_document.py` as `ParentDocumentRAGStrategy`.

**Key configuration:**

- `child_top_k: 10` — initial child search results
- `final_top_k: 5` — parent chunks returned
- Collection: `settings.parent_doc_collection` (e.g., "ragsmith_hierarchical")
- `cost_multiplier: 1.0` — no extra LLM or embedding cost

**Two-store retrieval:**

```python
# 1. Search children in Qdrant
child_results = await self.vector_store.search(
    query_vector=query_embedding,
    collection=self.settings.parent_doc_collection,
    top_k=self.child_top_k,
)

# 2. Deduplicate and fetch parents from PostgreSQL
parent_ids = deduplicate_by_parent(child_results)
async with async_session_maker() as session:
    parents = await session.execute(
        select(Chunk).where(Chunk.id.in_(parent_ids))
    )
```

**Metadata tracking:**

```python
metadata = {
    "role": "parent",
    "matched_children": parent_child_map.get(parent_id, []),
    "child_score": score,
}
```

**Prerequisites:** This strategy requires running `python scripts/ingest_hierarchical.py` to populate the hierarchical Qdrant collection and parent chunks in PostgreSQL. The script processes all existing documents, creating 128-token children linked to 512-token parents.
