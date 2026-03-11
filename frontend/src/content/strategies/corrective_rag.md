# Corrective RAG (CRAG)

## What It Is

Corrective RAG (CRAG) adds an **assessment gate** after retrieval that classifies each retrieved document as **Correct**, **Incorrect**, or **Ambiguous**. Based on this assessment, it conditionally triggers different actions — from using the context as-is to performing web search or query rewriting.

## What Problem It Solves

Standard RAG blindly trusts whatever the retriever returns. If the retrieved chunks are irrelevant or partially relevant, the LLM still tries to generate an answer from them — often producing hallucinated or misleading responses.

CRAG introduces a quality filter: if the retriever did a poor job, the system recognizes it and takes corrective action rather than proceeding with bad context.

## Pipeline

```
Query
  │
  ▼
┌──────────────────┐
│  Retrieve         │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Assess Each Doc  │
│  C / I / A        │
└────────┬─────────┘
         │
    ┌────┼────┐
    ▼    ▼    ▼
  Correct  Ambiguous  Incorrect
    │        │           │
    ▼        ▼           ▼
  Use as   Refine +    Web Search
   is      Re-query    or Rewrite
    │        │           │
    └────────┼───────────┘
             ▼
    ┌────────────────┐
    │  LLM Generate   │
    └───────┬────────┘
            ▼
          Answer
```

## How It Works

### Step 1: Standard Retrieval

Normal vector search to get initial candidate chunks.

### Step 2: Document Assessment

An LLM (or lightweight classifier) evaluates each retrieved document against the query:

- **Correct**: The document directly addresses the query
- **Incorrect**: The document is clearly irrelevant
- **Ambiguous**: The document is tangentially related

### Step 3: Conditional Action

Based on the aggregate assessment:

- **Mostly Correct**: Proceed to generation with the correct documents
- **Mostly Ambiguous**: Refine the query and re-retrieve, combine with original results
- **Mostly Incorrect**: Fall back to web search or completely reformulate the query

### Step 4: Knowledge Refinement

Correct and ambiguous documents undergo "knowledge refinement" — the system extracts only the relevant portions, stripping away noise before passing to the LLM.

## Key Concepts

### Assessment Criteria

The assessment prompt evaluates:
1. **Topic alignment**: Does the document discuss the same subject as the query?
2. **Information content**: Does it contain information that could answer the query?
3. **Specificity**: Is the information specific enough to be useful?

### Confidence Thresholds

- Score > 0.7 → Correct
- Score 0.3 - 0.7 → Ambiguous
- Score < 0.3 → Incorrect

### Knowledge Refinement

Unlike Self-RAG (which reflects on the answer), CRAG focuses on refining the **input context**. This is a key distinction — CRAG is a retrieval-corrective approach, while Self-RAG is a generation-corrective approach.

## When to Use

- When your **corpus may not contain answers** to all possible queries
- For **domain-specific applications** where retrieval quality varies widely
- When you need a **graceful fallback** mechanism for poor retrieval
- For **mixed-source systems** that can supplement internal docs with web search

## When NOT to Use

- When your corpus comprehensively covers all expected queries
- When web search fallback isn't available or appropriate
- When the extra latency of document assessment isn't acceptable

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Medium-High | Assessment adds LLM call, conditional re-retrieval |
| Accuracy | Very High | Catches bad retrieval before generation |
| Cost | High | Assessment LLM call + potential web search |
| Complexity | High | Assessment logic, conditional branching, web search integration |

## RAGSmith Status

**Coming Soon.** CRAG requires an assessment classifier and optional web search integration. The conditional branching logic will be implemented with configurable confidence thresholds for the C/I/A classification.
