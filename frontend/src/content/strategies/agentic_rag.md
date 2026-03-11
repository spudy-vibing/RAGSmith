# Agentic RAG

## What It Is

Agentic RAG uses a **multi-agent ReAct framework** where specialized agents handle different aspects of the RAG pipeline. A coordinator agent decides which tools to use (retrieval, calculation, comparison), delegates to specialist agents, and iterates until the answer is satisfactory.

## What Problem It Solves

Complex questions often can't be answered in a single retrieve-and-generate cycle. "Compare Apple's and Microsoft's revenue growth over the last 3 years" requires:

1. Retrieving Apple's revenue data for 3 years
2. Retrieving Microsoft's revenue data for 3 years
3. Calculating growth rates
4. Comparing and synthesizing

A single RAG call can't handle this. Agentic RAG decomposes the question into sub-tasks and handles each with the right tool.

## Pipeline

```
Query: "Compare Apple and Microsoft revenue growth"
  │
  ▼
┌────────────────────┐
│  Coordinator Agent  │  (ReAct loop)
│  "I need to..."     │
└────────┬───────────┘
         │
    ┌────┼────────────┐
    ▼    ▼            ▼
┌──────┐ ┌──────┐ ┌──────────┐
│Retriev│ │Retriev│ │Calculator│
│Apple  │ │MSFT   │ │Agent     │
│Agent  │ │Agent  │ │          │
└──┬───┘ └──┬───┘ └────┬─────┘
   │        │           │
   └────────┼───────────┘
            ▼
   ┌────────────────┐
   │ Synthesis Agent │
   └───────┬────────┘
           ▼
         Answer
```

## How It Works

### Step 1: Query Analysis

The coordinator agent analyzes the query to determine what sub-tasks are needed and which tools/agents to invoke.

### Step 2: ReAct Loop

The agent follows the Reason-Act pattern:
- **Reason**: Think about what information is still needed
- **Act**: Choose and execute a tool (retrieve, calculate, look up)
- **Observe**: Process the tool's output
- **Repeat**: Until the answer is complete

### Step 3: Tool Selection

Available tools include:
- **Vector retrieval**: Search the document corpus
- **Structured query**: Look up specific financial data
- **Calculator**: Compute ratios, growth rates, comparisons
- **Summarizer**: Condense long passages

### Step 4: Answer Synthesis

Once all sub-tasks are complete, a synthesis step combines the results into a coherent, comprehensive answer.

## Key Concepts

### ReAct Framework

ReAct (Reason + Act) alternates between reasoning traces and actions:

```
Thought: I need Apple's revenue for 2022-2024.
Action: retrieve("Apple Inc annual revenue 2022 2023 2024")
Observation: [Retrieved chunks about Apple revenue...]
Thought: I found Apple's numbers. Now I need Microsoft's.
Action: retrieve("Microsoft annual revenue 2022 2023 2024")
Observation: [Retrieved chunks about Microsoft revenue...]
Thought: Now I can calculate and compare growth rates.
Action: calculate("growth rate comparison")
Answer: [Final comparison]
```

### Agent Specialization

Different agents can be optimized for different tasks:
- **Retrieval agent**: Knows how to formulate effective search queries
- **Analysis agent**: Specialized in financial calculations and comparisons
- **Synthesis agent**: Excels at combining multiple sources into coherent answers

## When to Use

- **Multi-step questions** that require decomposition
- **Cross-document comparisons** (multiple companies, time periods)
- **Questions requiring computation** (ratios, percentages, trends)
- When the answer requires **different types of reasoning**

## When NOT to Use

- Simple single-fact questions
- When **latency must be low** — agent loops are slow
- When **cost is a major concern** — many LLM calls per query
- For questions that a single retrieval can answer

## Tradeoffs

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Latency | Very High (~20-60s) | Multiple agent iterations |
| Accuracy | Very High | Can handle complex multi-step reasoning |
| Cost | Very High (3-5x) | Multiple LLM calls per agent step |
| Complexity | Very High | Agent orchestration, tool management, loop control |

## RAGSmith Status

**Coming Soon.** Agentic RAG requires a ReAct orchestration framework, tool definitions, and agent specialization. The existing async strategy pattern provides a foundation, but the agent loop and tool-use protocol need to be built from scratch.
