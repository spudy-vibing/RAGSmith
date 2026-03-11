# Semantic Chunking RAG

## What It Is

Semantic Chunking RAG retrieves a broad set of candidate chunks, then **re-groups them by semantic similarity** before passing them to the LLM. Instead of feeding the model 5 potentially scattered chunks, it delivers coherent clusters of related information — improving the LLM's ability to synthesize a comprehensive answer.

## What Problem It Solves

Standard retrieval returns the top-K chunks ranked individually by relevance. But these chunks may come from completely different parts of different documents, creating a fragmented context. The LLM has to mentally piece together scattered information, which can lead to incomplete or confused answers.

Semantic Chunking solves this by ensuring each "context group" is internally coherent. If three chunks all discuss revenue growth, they're grouped together — giving the LLM a complete picture of that topic rather than isolated snippets.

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
│  Re-embed Chunks   │  (batch embedding of all 20)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Cosine Similarity │  (20×20 pairwise matrix)
│      Matrix        │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Greedy Grouping   │  (threshold = 0.75)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Top 5 Groups      │  (sorted by best chunk score)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  LLM Generate      │  (grouped context)
└────────┬──────────┘
         │
         ▼
       Answer
```

## How It Works

### Step 1: Broad Retrieval

Retrieve 20 candidate chunks via vector search (4x the final count). This wider net ensures we don't miss relevant information that might group well together.

### Step 2: Batch Re-embedding

All 20 chunk texts are embedded in a single batch call. These embeddings represent chunk-to-chunk similarity (as opposed to the original query-to-chunk similarity used for retrieval).

### Step 3: Cosine Similarity Matrix

A 20×20 pairwise similarity matrix is computed using numpy:

```python
norms = np.linalg.norm(emb_matrix, axis=1, keepdims=True)
norms = np.where(norms == 0, 1, norms)  # avoid division by zero
normalized = emb_matrix / norms
sim_matrix = normalized @ normalized.T
```

### Step 4: Greedy Grouping

Chunks are assigned to groups using a greedy algorithm:

1. Process chunks in order of their original retrieval score
2. For each chunk, try to assign it to an existing group
3. A chunk joins a group only if its similarity to **all** existing group members exceeds 0.75
4. If no group is compatible, start a new group
5. This ensures every chunk in a group is semantically related to every other chunk

### Step 5: Group Selection

Groups are ranked by their best individual chunk score (the highest-scoring chunk in the group). The top 5 groups are selected, and chunks within each group are merged into a single context passage.

## Key Algorithms

### Greedy Grouping vs. Clustering

Unlike k-means or hierarchical clustering, greedy grouping has a key advantage: **every pair** within a group meets the similarity threshold. K-means can group dissimilar items if they're closest to the same centroid. The greedy approach guarantees intra-group coherence at the cost of potentially creating more, smaller groups.

### Threshold Selection (0.75)

The similarity threshold of 0.75 was chosen because:
- Below 0.7: Groups become too loose, mixing unrelated topics
- Above 0.8: Most chunks form singleton groups, defeating the purpose
- 0.75 balances group coherence with group size

## When to Use

- When answers require **synthesizing information** from multiple related passages
- For **complex questions** about SEC filings that span multiple subsections
- When you observe the LLM **giving fragmented or incomplete answers** with Naive RAG
- When document chunks have **high topical overlap** (common in financial disclosures)

## When NOT to Use

- For **simple factual lookups** where a single chunk suffices
- When **latency is critical** — the re-embedding step adds significant time
- When chunks are already **well-organized** by topic (e.g., section-level chunking)

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Medium (~8-12s) | Extra batch embedding + matrix computation |
| Accuracy | High | Coherent context improves synthesis quality |
| Cost | Medium (1.5x) | Extra embedding calls for 20 chunks |
| Complexity | Medium | Numpy matrix ops + greedy grouping logic |

## RAGSmith Implementation

RAGSmith's Semantic Chunking lives in `backend/app/strategies/semantic_chunking.py` as `SemanticChunkingRAGStrategy`.

**Key configuration:**

- `initial_top_k: 20` — broad retrieval pool
- `similarity_threshold: 0.75` — cosine similarity for grouping
- `final_groups: 5` — number of groups to return
- `cost_multiplier: 1.5` — accounts for extra embedding calls

**Grouping algorithm:**

```python
def _greedy_group(self, sim_matrix, threshold):
    groups = []
    for i in range(len(sim_matrix)):
        placed = False
        for group in groups:
            if all(sim_matrix[i][j] >= threshold for j in group):
                group.append(i)
                placed = True
                break
        if not placed:
            groups.append([i])
    return groups
```

**Context format:** Each group is presented as a merged passage with metadata:

```
--- Group 1 (3 chunks, best score: 0.91) ---
[concatenated chunk texts]
```

This format helps the LLM understand that the chunks within each group are topically related.
