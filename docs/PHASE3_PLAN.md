# Phase 3: Retrieval Enhancement — Implementation Plan

## Context
Phase 2 is complete (Naive RAG + Hybrid Search + evaluation + WebSocket + dashboard). Phase 3 adds 4 new RAG strategies that enhance retrieval quality in different ways. All strategies reuse the existing `BaseRAGStrategy` pattern and the 3,122 chunks already in Qdrant (except Parent Doc which needs its own collection).

---

## Key Decisions

| Strategy | Approach | Why |
|----------|----------|-----|
| **Semantic Chunking** | Query-time grouping of existing chunks by embedding similarity | Avoids re-ingestion; works with current 3,122 chunks |
| **Parent Document** | New Qdrant collection (`ragsmith_hierarchical`) with 128-tok children; 512-tok parents in PostgreSQL | `ChunkingService.hierarchical_chunk()` already implemented; needs one-time ingestion script |
| **Reranking** | `cross-encoder/ms-marco-MiniLM-L-6-v2` via sentence-transformers (local, no API cost) | 80MB model, ~100ms for 20 pairs on CPU; singleton to avoid reload |
| **Multi-Query** | LLM generates 3 variations → parallel retrieve → RRF fusion | Reuses existing `reciprocal_rank_fusion()`; 3 variations balances speed vs recall for Ollama |

**Frontend:** Defer ChunkTree/ChunkHighlighter to later. Only add `debug_info` display for Multi-Query's query variations.

---

## Build Order (10 steps)

### Step 1: Config settings
**Modify:** `backend/app/config.py`

Add to Settings class:
```python
# Phase 3: Reranking
reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
reranker_initial_top_k: int = 20
reranker_final_top_k: int = 5

# Phase 3: Parent Document
parent_doc_collection: str = "ragsmith_hierarchical"
parent_chunk_size: int = 512
child_chunk_size: int = 128

# Phase 3: Multi-Query
multi_query_variations: int = 3
multi_query_per_variation_top_k: int = 10

# Phase 3: Semantic Chunking
semantic_similarity_threshold: float = 0.75
```

### Step 2: VectorStoreService — add `get_points_by_ids()`
**Modify:** `backend/app/services/vector_store.py`

Uses Qdrant's `client.retrieve(collection_name, ids, with_payload=True)`. Needed by Parent Document strategy.

### Step 3: Create RerankerService
**Create:** `backend/app/services/reranker.py`

- Singleton pattern — model loaded once per process, lazy on first call
- `_rerank_sync()` runs `CrossEncoder.predict()` synchronously
- `rerank()` wraps in `asyncio.run_in_executor()` to avoid blocking event loop
- Returns chunks with `rerank_score` and `original_score`

### Step 4: Semantic Chunking strategy
**Create:** `backend/app/strategies/semantic_chunking.py`

Pipeline:
1. Embed query → vector search top-20
2. `embed_batch()` all 20 retrieved chunk texts
3. Group adjacent chunks by cosine similarity > threshold (greedy merge using numpy)
4. Score groups by average retrieval score
5. Return top-5 merged groups as `RetrievalResult`s

### Step 5: Reranking strategy
**Create:** `backend/app/strategies/reranking.py`

Pipeline:
1. Vector search top-20 (high recall)
2. Cross-encoder rerank via `RerankerService.rerank()` → top-5 (high precision)
3. Generate from reranked chunks

Expected time: 5-8s.

### Step 6: Multi-Query strategy
**Create:** `backend/app/strategies/multi_query.py`

Pipeline:
1. LLM generates 2 alternative phrasings (temp=0.7, max_tokens=200)
2. `asyncio.gather()` retrieves top-10 for each of 3 queries (original + 2 variations)
3. `reciprocal_rank_fusion()` across all 3 result lists
4. Take top-5, generate answer
5. Store `query_variations` in `debug_info`

Expected time: 12-15s.

### Step 7: Hierarchical ingestion script
**Create:** `backend/scripts/ingest_hierarchical.py`

One-time script:
1. Reads all 75 documents from PostgreSQL (`processed_text`)
2. `ChunkingService.hierarchical_chunk(text, 128, 512)` per document
3. Parents → PostgreSQL only (Chunk rows with `chunk_type=HIERARCHICAL`, `parent_chunk_id=NULL`)
4. Children → Qdrant `ragsmith_hierarchical` collection + PostgreSQL (with `parent_chunk_id` FK populated, `embedding_id` set)
5. Each child's Qdrant payload includes `parent_chunk_id` for retrieval-time lookup

Expected: ~6,000-10,000 child chunks, runtime 30-60 min.

### Step 8: Parent Document strategy
**Create:** `backend/app/strategies/parent_document.py`

Pipeline:
1. Embed query → search `ragsmith_hierarchical` for top-10 children
2. Extract `parent_chunk_id` from each child's Qdrant payload
3. Deduplicate parents (multiple children → same parent), keep best child score
4. Fetch parent texts from PostgreSQL via `async_session_maker`
5. Return top-5 parent chunks for generation

Expected time: 4-8s.

### Step 9: Register all strategies
**Modify:** `backend/app/strategies/registry.py`

Import + register all 4 new strategy classes in `_register_all_strategies()`.

### Step 10: Frontend — debug_info display
**Modify:** `frontend/src/lib/api.ts` — add `debug_info?: Record<string, unknown>` to `StrategyResult`
**Modify:** `frontend/src/components/ResultCard.tsx` — collapsible "Query Variations" section when `debug_info.query_variations` present

---

## Files Summary

| Action | File | Purpose |
|--------|------|---------|
| MODIFY | `backend/app/config.py` | New settings for all 4 strategies |
| MODIFY | `backend/app/services/vector_store.py` | Add `get_points_by_ids()` |
| CREATE | `backend/app/services/reranker.py` | Cross-encoder singleton service |
| CREATE | `backend/app/strategies/semantic_chunking.py` | Semantic grouping strategy |
| CREATE | `backend/app/strategies/reranking.py` | Two-stage reranking strategy |
| CREATE | `backend/app/strategies/multi_query.py` | Query expansion + RRF strategy |
| CREATE | `backend/scripts/ingest_hierarchical.py` | One-time hierarchical ingestion |
| CREATE | `backend/app/strategies/parent_document.py` | Child→parent expansion strategy |
| MODIFY | `backend/app/strategies/registry.py` | Register 4 new strategies |
| MODIFY | `frontend/src/lib/api.ts` | Add `debug_info` to StrategyResult type |
| MODIFY | `frontend/src/components/ResultCard.tsx` | Show query variations |

No Alembic migration needed (Chunk table already has `parent_chunk_id`, `chunk_type=HIERARCHICAL`).
No new API routes. No orchestrator changes.

---

## Existing Infrastructure Reused

- `BaseRAGStrategy` pattern (base.py) — all 4 strategies extend it
- `EmbeddingService.embed_text()` / `embed_batch()` — used by all strategies
- `VectorStoreService.search()` — used by all strategies
- `LLMService.generate()` — used by all strategies for answer generation + Multi-Query for variations
- `reciprocal_rank_fusion()` from `bm25.py` — used by Multi-Query (accepts N result lists)
- `ChunkingService.hierarchical_chunk()` — already fully implemented, used by ingestion script
- `Chunk` model with `parent_chunk_id` FK — already in schema
- `sentence-transformers` — already in requirements.txt
- `numpy` — available via sentence-transformers deps

---

## Verification

After each strategy:
```bash
curl -X POST localhost:8000/api/tests/single \
  -H 'Content-Type: application/json' \
  -d '{"query":"What were Apple total net sales for fiscal year 2023?","strategies":["<name>"]}'
```

Final end-to-end: run all 6 strategies together:
```bash
curl -X POST localhost:8000/api/tests/single \
  -H 'Content-Type: application/json' \
  -d '{"query":"What were Apple total net sales for fiscal year 2023?","strategies":["naive","hybrid","semantic_chunking","reranking","multi_query","parent_document"]}'
```

Confirm: <60s total, all return faithfulness + answer_relevancy scores.

---

## Timeout Risk

| Strategy | Expected | Risk | Mitigation |
|----------|----------|------|------------|
| semantic_chunking | 8-12s | Medium (20 embed calls) | `embed_batch()` not sequential |
| reranking | 5-8s | Low | CPU cross-encoder fast |
| multi_query | 12-15s | Medium (2 LLM calls) | Reduce to 2 variations if slow |
| parent_document | 4-8s | Low | Small child collection |
