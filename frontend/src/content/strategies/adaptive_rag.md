# Adaptive RAG (HyDE)

## What It Is

Adaptive RAG with HyDE (Hypothetical Document Embeddings) generates a **hypothetical answer** to the query first, embeds that hypothetical answer, and uses its embedding for retrieval. The intuition: a hypothetical answer is closer in embedding space to actual answer-containing documents than the question itself is.

## What Problem It Solves

Questions and answers live in different regions of embedding space. "What is Apple's revenue recognition policy?" is semantically distant from "The Company recognizes revenue when control of goods or services is transferred to customers in an amount that reflects the consideration the Company expects to receive."

By generating a hypothetical answer, HyDE bridges this gap. The hypothetical answer uses the same vocabulary and structure as real document passages, making the embedding search much more effective.

## Pipeline

```
Query: "What is Apple's revenue recognition policy?"
  │
  ▼
┌──────────────────────────┐
│  LLM: Generate Hypothetical│
│  Answer (no retrieval)      │
└──────────┬─────────────────┘
           │
           ▼
  "The Company recognizes revenue
   when control of goods or services
   is transferred to customers..."
           │
           ▼
┌──────────────────────┐
│  Embed Hypothetical   │
│  Answer               │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Vector Search        │  (using hypo-answer embedding)
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  LLM Generate         │  (with real retrieved context)
└──────────┬───────────┘
           │
           ▼
         Answer
```

## How It Works

### Step 1: Hypothetical Answer Generation

The LLM generates a plausible answer to the query **without any retrieved context**. This answer may contain fabricated specifics, but its language, structure, and terminology will match real documents.

### Step 2: Hypothetical Embedding

Instead of embedding the short query, we embed the longer hypothetical answer. This produces a vector that's more representative of answer-containing document passages.

### Step 3: Retrieval

The hypothetical answer embedding is used for vector search. Because it shares vocabulary and structure with real answer passages, it retrieves more relevant results than the original query embedding.

### Step 4: Grounded Generation

The original query is answered using the **real** retrieved context, not the hypothetical answer. The hypothesis was only used for better retrieval — the final answer is fully grounded.

## Key Concepts

### Why This Works

Embedding models map semantically similar text to nearby vectors. A hypothetical answer about revenue recognition will be near real text about revenue recognition, even if it contains made-up numbers. The key insight is that **topic and structure similarity matters more than factual accuracy** for retrieval purposes.

### Query-Document Asymmetry

Questions are short, abstract, and use interrogative forms. Documents are long, specific, and use declarative forms. This asymmetry means query embeddings often don't land near the most relevant document embeddings. HyDE eliminates this asymmetry by converting the question into a document-like form.

### Cost Consideration

HyDE requires an extra LLM call before retrieval. This doubles the LLM cost compared to Naive RAG. However, if the improved retrieval quality leads to better answers, the tradeoff can be worthwhile.

## When to Use

- When there's a **vocabulary gap** between how users ask questions and how documents are written
- For **technical or domain-specific** queries (SEC filing language differs from natural questions)
- When **query reformulation** would help but you want it to be automatic
- For **abstractive questions** ("What is the company's strategy?") rather than extractive ones

## When NOT to Use

- For **specific factual queries** ("What was Q3 revenue?") — the original query is already precise
- When **cost is a concern** — doubles the LLM usage
- When **latency is critical** — adds a full LLM generation step before retrieval
- When the LLM might generate a **misleading hypothesis** for niche topics

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Medium-High (~10-15s) | Extra LLM call for hypothesis generation |
| Accuracy | High | Bridges the query-document vocabulary gap |
| Cost | High (2x) | Two LLM calls per query |
| Complexity | Low-Medium | Simple concept, straightforward implementation |

## RAGSmith Status

**Coming Soon.** HyDE is one of the simpler advanced strategies to implement — it primarily requires a hypothesis generation prompt and routing the embedding through the hypothetical answer instead of the query. The `cost_multiplier` is pre-configured at 2.0 to account for the extra LLM call.
