# RAPTOR

## What It Is

RAPTOR (Recursive Abstractive Processing for Tree-Organized Retrieval) builds a **hierarchical summary tree** from document chunks. Leaf nodes are original chunks; higher levels are LLM-generated summaries of clusters. Queries can match at any level — from specific details to high-level themes.

## What Problem It Solves

Flat retrieval struggles with questions at different abstraction levels. "What was Q3 revenue?" needs a specific number from a specific chunk. But "What is the company's overall growth strategy?" requires synthesizing information from dozens of chunks across multiple sections.

RAPTOR solves this by pre-computing summaries at multiple levels. A query about overall strategy matches a high-level summary node, while a specific revenue question matches a leaf chunk. The right level of detail is always available.

## Pipeline

```
Document Chunks (leaves)
  │
  ▼
┌──────────────────────┐
│  Embed + Cluster      │  (k-means or Gaussian mixture)
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  LLM Summarize Each   │  (one summary per cluster)
│  Cluster → Level 1     │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Repeat: Cluster +    │  (Level 1 → Level 2 → ...)
│  Summarize until root  │
└──────────┬───────────┘
           │
           ▼
      Summary Tree

Query → Search all levels → Retrieve best matches → LLM Generate
```

## How It Works

### Step 1: Leaf Clustering

Original document chunks are embedded and clustered (typically using Gaussian Mixture Models for soft clustering, allowing chunks to belong to multiple clusters).

### Step 2: Recursive Summarization

Each cluster is summarized by an LLM into a single node. These summaries become the next level of the tree. The process repeats until a single root summary remains.

### Step 3: Multi-Level Retrieval

At query time, all nodes (leaves + summaries) are searched. The query might match:
- **Leaf nodes** for specific details
- **Mid-level summaries** for section-level understanding
- **Root summary** for document-level themes

## Key Concepts

### Tree Structure

```
           [Root: Company Overview]
          /                        \
   [Financials Summary]     [Operations Summary]
    /        \                /           \
 [Revenue]  [Expenses]   [Products]   [Markets]
  / | \      / | \          / \          / \
 c1 c2 c3  c4 c5 c6      c7 c8       c9 c10
```

### Why GMM Over K-Means?

Gaussian Mixture Models allow soft clustering — a chunk about "revenue from operations" can belong to both the "financials" and "operations" clusters. K-means forces hard assignment, potentially missing cross-topic connections.

## When to Use

- For **questions at different abstraction levels** (detail vs. theme)
- With **long documents** (10-K filings, 100+ pages) that benefit from hierarchical organization
- When users ask **both specific and broad questions** about the same corpus

## When NOT to Use

- For small document collections where the overhead isn't justified
- When all queries target specific facts (leaves are sufficient)
- When real-time ingestion is needed (tree construction is expensive)

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Low (at query time) | Pre-built tree, standard vector search |
| Accuracy | Very High | Right abstraction level for each query |
| Cost | Very High (ingestion) | LLM summarization at every tree level |
| Complexity | High | Tree construction, GMM clustering, recursive summarization |

## RAGSmith Status

**Coming Soon.** RAPTOR requires significant ingestion-time computation (clustering + recursive LLM summarization). The pre-existing `ChunkingService.hierarchical_chunk()` method provides a foundation for the leaf-level chunking.
