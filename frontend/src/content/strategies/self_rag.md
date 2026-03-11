# Self-RAG

## What It Is

Self-RAG adds a **reflection and retry loop** to the RAG pipeline. After retrieving and generating, the LLM critiques its own output — assessing whether the retrieved context was relevant and the answer was grounded in it. If the critique identifies problems, the system re-queries with a refined approach (up to 3 iterations).

## What Problem It Solves

Standard RAG is "one-shot" — whatever is retrieved is used, and whatever is generated is returned. There's no quality gate. If the initial retrieval misses key information or the LLM hallucinates despite having good context, there's no mechanism to catch and correct this.

Self-RAG introduces self-awareness: the system can recognize when it doesn't have enough information and take corrective action rather than confidently returning a poor answer.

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
│  Generate         │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐     ┌──────────────┐
│  Self-Critique    │────▶│  Re-Query    │ (if critique fails)
│  - Relevance?     │     │  (refined)   │
│  - Grounded?      │     └──────┬───────┘
│  - Complete?      │            │
└────────┬─────────┘            │
         │                      │
         │◀─────────────────────┘
         │         (max 3 iterations)
         ▼
       Answer (with confidence)
```

## How It Works

### Step 1: Initial Retrieval and Generation

Standard RAG pipeline: embed query → vector search → LLM generation.

### Step 2: Self-Critique

The LLM evaluates its own output along three dimensions:

- **Retrieval relevance**: Are the retrieved chunks actually relevant to the query?
- **Groundedness**: Is the generated answer supported by the retrieved chunks?
- **Completeness**: Does the answer fully address the user's question?

### Step 3: Conditional Re-Query

If the critique identifies issues:
- **Irrelevant retrieval**: Reformulate the query and retrieve again
- **Poor groundedness**: Regenerate with stricter instructions
- **Incomplete**: Retrieve additional context and append to the answer

### Step 4: Iteration Limit

The loop runs at most 3 times to prevent infinite cycles. After 3 attempts, the best answer is returned with a confidence indicator.

## Key Concepts

### Critique Tokens

The original Self-RAG paper introduces special tokens that the model generates to signal its assessment:

- `[Retrieve]` — should I retrieve more information?
- `[IsRel]` — is the retrieved passage relevant?
- `[IsSup]` — is the response supported by the passage?
- `[IsUse]` — is the response useful to the user?

In practice, RAGSmith implements this as structured LLM prompts rather than fine-tuned special tokens.

### Confidence Scoring

Each iteration produces a confidence score. The system tracks whether quality improves across iterations and returns the best result.

## When to Use

- For **high-stakes queries** where accuracy is critical
- When **hallucination risk** is high (complex financial questions)
- For **ambiguous queries** that may need refinement
- When you'd rather have "I don't know" than a wrong answer

## When NOT to Use

- When **latency is critical** — each iteration adds a full RAG cycle
- For simple factual queries where one-shot retrieval suffices
- When **cost is a concern** — potentially 3x the LLM calls

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | High (~15-30s) | Up to 3 full RAG iterations |
| Accuracy | Very High | Self-correction catches errors |
| Cost | High (up to 3x) | Multiple LLM calls per iteration |
| Complexity | High | Critique prompts, loop management, convergence logic |

## RAGSmith Status

**Coming Soon.** Self-RAG requires careful prompt engineering for the critique step and iteration management with convergence detection. The max-3-iteration limit is already specified in the project configuration.
