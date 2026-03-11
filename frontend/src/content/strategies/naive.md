# Naive RAG

## What It Is

Naive RAG is the foundational retrieval-augmented generation approach. It's the simplest possible RAG pipeline: embed the user's query, find the most similar document chunks via vector search, and pass those chunks as context to an LLM for answer generation.

Despite its simplicity, Naive RAG is surprisingly effective and serves as the baseline against which all other strategies are measured.

## What Problem It Solves

LLMs have a knowledge cutoff and can hallucinate facts. By retrieving relevant document passages and injecting them into the prompt, RAG grounds the LLM's response in actual source material — dramatically reducing hallucination and enabling answers about private or recent data.

## Pipeline

```
Query
  │
  ▼
┌─────────────────┐
│  Embed Query     │  (nomic-embed-text, 768 dims)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Vector Search   │  (Qdrant, cosine similarity, top-5)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Build Prompt    │  (system instructions + retrieved chunks + query)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Generate    │  (llama3.2 via Ollama)
└────────┬────────┘
         │
         ▼
       Answer
```

## How It Works

### Step 1: Query Embedding

The user's natural language query is converted into a dense vector using the same embedding model that was used during document ingestion. In RAGSmith, this is `nomic-embed-text` (768 dimensions) running locally via Ollama.

### Step 2: Vector Similarity Search

The query embedding is compared against all stored chunk embeddings in Qdrant using cosine similarity. Chunks scoring above the similarity threshold (0.3) are returned, ranked by score, and capped at `top_k=5`.

### Step 3: Context Assembly

Retrieved chunks are concatenated into a context string with clear separators:

```
--- Chunk 1 (score: 0.87) ---
[chunk text]

--- Chunk 2 (score: 0.82) ---
[chunk text]
...
```

### Step 4: LLM Generation

The context and original query are combined into a prompt with instructions to answer based ONLY on the provided context. The LLM generates a grounded response.

## Key Algorithms

### Cosine Similarity

The core retrieval mechanism. Measures the angle between two vectors — values range from -1 (opposite) to 1 (identical). For normalized embeddings, this simplifies to a dot product.

```
similarity(a, b) = (a · b) / (||a|| × ||b||)
```

### Top-K Selection

After scoring all chunks, only the top K results are returned. This controls how much context the LLM sees — too few chunks may miss relevant information, too many may introduce noise.

## When to Use

- As a **baseline** for comparing more advanced strategies
- When you need **fast, simple** retrieval with minimal latency
- When documents are **well-chunked** and queries are straightforward
- When **cost** is a concern — uses only one embedding call and one LLM call

## When NOT to Use

- When queries use **different vocabulary** than the source documents (keyword mismatch)
- When you need **multi-hop reasoning** across several document sections
- When retrieval quality is critical and **precision matters more than speed**
- When documents contain **structured data** (tables, relationships) that need special handling

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Low (~3-5s) | One embed + one search + one LLM call |
| Accuracy | Moderate | Depends heavily on chunk quality and embedding model |
| Cost | Low (1x) | Minimal LLM usage — single generation call |
| Complexity | Minimal | Easiest to understand, debug, and maintain |

## RAGSmith Implementation

RAGSmith's Naive RAG lives in `backend/app/strategies/naive.py` as `NaiveRAGStrategy`.

**Key configuration:**

- `top_k: 5` — number of chunks to retrieve
- `similarity_threshold: 0.3` — minimum cosine similarity to include a chunk
- `temperature: 0.1` — low temperature for factual, deterministic answers
- `max_tokens: 500` — cap on generation length

**Retrieve method:**

```python
async def retrieve(self, query: str) -> list[RetrievalResult]:
    query_embedding = await self.embedding_service.embed_text(query)
    results = await self.vector_store.search(
        query_vector=query_embedding,
        top_k=self.top_k,
        score_threshold=self.similarity_threshold,
    )
    return [RetrievalResult(chunk_id=r.id, text=r.text, score=r.score, ...) for r in results]
```

**Prompt template:**

```
You are a helpful assistant analyzing SEC filings. Answer the question
based ONLY on the provided context from SEC filings. If the context
doesn't contain enough information to answer, say so.

Context from SEC filings:
[retrieved chunks]

Question: [user query]
```

The `execute()` method in the base class orchestrates the full pipeline: `retrieve() → generate() → collect metrics → return StrategyResult`.
