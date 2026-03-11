# Graph RAG

## What It Is

Graph RAG builds a **knowledge graph** from documents and uses graph traversal to find related entities and relationships. Instead of relying solely on text similarity, it captures structured connections — like which companies are subsidiaries, which executives hold which roles, or how financial instruments relate.

## What Problem It Solves

Vector search treats each chunk as an independent unit. It can't follow relationships like "Company A acquired Company B, which operates in sector X." A knowledge graph explicitly stores these relationships as edges between entity nodes, enabling multi-hop reasoning that's impossible with flat retrieval.

For SEC filings specifically, this matters because:

- **10-K filings** contain complex entity relationships (subsidiaries, joint ventures, key personnel)
- **Financial instruments** have hierarchical structures (debt → tranches → covenants)
- **Cross-references** between filings connect events across time

## Pipeline

```
Query
  │
  ├─────────────────────────┐
  ▼                         ▼
┌──────────────┐    ┌───────────────┐
│ Vector Search │    │ Entity Extraction│
│  (candidates) │    │ + Cypher Query   │
└──────┬───────┘    └───────┬───────────┘
       │                    │
       └────────┬───────────┘
                ▼
       ┌────────────────┐
       │  Merge Context  │
       │ (chunks + graph)│
       └───────┬────────┘
               ▼
       ┌────────────────┐
       │  LLM Generate   │
       └───────┬────────┘
               ▼
             Answer
```

## How It Works

### Step 1: Graph Construction (Ingestion)

During document ingestion, an LLM extracts entities (companies, people, financial terms) and relationships (acquired, manages, reports_to) from each chunk. These are stored as nodes and edges in Neo4j.

### Step 2: Query Understanding

The query is analyzed to identify mentioned entities and the type of relationship being asked about.

### Step 3: Graph Traversal

Cypher queries traverse the knowledge graph, starting from identified entities and following relevant relationship types. This returns structured context that vector search can't provide.

### Step 4: Hybrid Context

Graph results (structured relationships) are combined with vector search results (relevant text passages) to give the LLM both factual relationships and supporting text.

## Key Concepts

### Knowledge Graph Structure

```
(Apple Inc.) --[FILED]--> (10-K 2024)
(Apple Inc.) --[HAS_SUBSIDIARY]--> (Apple Services)
(Tim Cook)   --[CEO_OF]--> (Apple Inc.)
(Apple Inc.) --[REVENUE: $383B]--> (FY2024)
```

### Cypher Queries

Neo4j's query language enables expressive graph patterns:

```cypher
MATCH (c:Company)-[:HAS_SUBSIDIARY]->(s:Company)
WHERE c.name = 'Apple Inc.'
RETURN s.name, s.sector
```

## When to Use

- Questions about **entity relationships** ("Who are the subsidiaries?")
- **Multi-hop reasoning** ("Which segments of acquired companies grew?")
- When relationships between entities are **critical to the answer**

## When NOT to Use

- Simple factual lookups that don't involve relationships
- When graph construction cost isn't justified by query patterns
- For small document collections where relationships are simple

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Medium | Graph traversal + vector search |
| Accuracy | Very High | Captures structured relationships |
| Cost | High | LLM entity extraction at ingestion time |
| Complexity | High | Requires Neo4j, entity extraction pipeline |

## RAGSmith Status

**Coming Soon.** Graph RAG requires Neo4j integration and an entity extraction pipeline during ingestion. The infrastructure flag `requires_neo4j` is already defined in the strategy base class.
