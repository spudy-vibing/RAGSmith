export interface StrategyMeta {
  id: string
  title: string
  category: StrategyCategory
  difficulty: 'beginner' | 'intermediate' | 'advanced'
  implemented: boolean
  description: string
}

export type StrategyCategory = 'basic' | 'retrieval' | 'hierarchical' | 'self-corrective' | 'agentic'

export const categoryLabels: Record<StrategyCategory, string> = {
  basic: 'Basic',
  retrieval: 'Retrieval Enhancement',
  hierarchical: 'Hierarchical',
  'self-corrective': 'Self-Corrective',
  agentic: 'Agentic',
}

export const categoryOrder: StrategyCategory[] = [
  'basic',
  'retrieval',
  'hierarchical',
  'self-corrective',
  'agentic',
]

export const strategies: StrategyMeta[] = [
  {
    id: 'naive',
    title: 'Naive RAG',
    category: 'basic',
    difficulty: 'beginner',
    implemented: true,
    description:
      'The foundational RAG approach: embed the query, find similar chunks via vector search, and pass them as context to an LLM. Simple, fast, and the baseline for all other strategies.',
  },
  {
    id: 'hybrid',
    title: 'Hybrid Search',
    category: 'basic',
    difficulty: 'beginner',
    implemented: true,
    description:
      'Combines vector similarity search with BM25 keyword matching using Reciprocal Rank Fusion. Captures both semantic meaning and exact keyword matches for more robust retrieval.',
  },
  {
    id: 'semantic_chunking',
    title: 'Semantic Chunking',
    category: 'retrieval',
    difficulty: 'intermediate',
    implemented: true,
    description:
      'Re-groups retrieved chunks by semantic similarity before passing to the LLM, ensuring the context window contains coherent, related information rather than scattered fragments.',
  },
  {
    id: 'reranking',
    title: 'Reranking',
    category: 'retrieval',
    difficulty: 'intermediate',
    implemented: true,
    description:
      'Uses a cross-encoder model to re-score retrieved chunks against the query. Cross-encoders see query and document together, enabling much finer relevance judgments than bi-encoder similarity.',
  },
  {
    id: 'multi_query',
    title: 'Multi-Query',
    category: 'retrieval',
    difficulty: 'intermediate',
    implemented: true,
    description:
      'Generates multiple reformulations of the user query using an LLM, retrieves for each variation independently, then fuses results with RRF. Overcomes the single-query vocabulary limitation.',
  },
  {
    id: 'parent_document',
    title: 'Parent Document',
    category: 'hierarchical',
    difficulty: 'intermediate',
    implemented: true,
    description:
      'Searches small, precise child chunks (128 tokens) for accurate matching, then returns their larger parent chunks (512 tokens) for richer context. Best of both worlds for retrieval precision and generation quality.',
  },
  {
    id: 'graph_rag',
    title: 'Graph RAG',
    category: 'hierarchical',
    difficulty: 'advanced',
    implemented: false,
    description:
      'Builds a knowledge graph from documents and uses graph traversal (Neo4j + Cypher) to find related entities and relationships, capturing structured connections that vector search misses.',
  },
  {
    id: 'raptor',
    title: 'RAPTOR',
    category: 'hierarchical',
    difficulty: 'advanced',
    implemented: false,
    description:
      'Recursively clusters and summarizes document chunks into a tree hierarchy. Queries can retrieve at different abstraction levels — from specific details to high-level summaries.',
  },
  {
    id: 'self_rag',
    title: 'Self-RAG',
    category: 'self-corrective',
    difficulty: 'advanced',
    implemented: false,
    description:
      'The LLM reflects on its own retrieval and generation quality, deciding whether to re-query, filter irrelevant chunks, or regenerate. Implements a critique-and-retry loop (max 3 iterations).',
  },
  {
    id: 'corrective_rag',
    title: 'Corrective RAG (CRAG)',
    category: 'self-corrective',
    difficulty: 'advanced',
    implemented: false,
    description:
      'Assesses retrieved documents as Correct, Incorrect, or Ambiguous, then conditionally triggers web search or query rewriting to improve context before generation.',
  },
  {
    id: 'agentic_rag',
    title: 'Agentic RAG',
    category: 'agentic',
    difficulty: 'advanced',
    implemented: false,
    description:
      'A multi-agent ReAct system where specialized agents handle retrieval, analysis, and synthesis. Agents reason about what tools to use and iterate until the answer is satisfactory.',
  },
  {
    id: 'adaptive_rag',
    title: 'Adaptive RAG (HyDE)',
    category: 'agentic',
    difficulty: 'advanced',
    implemented: false,
    description:
      'Generates a hypothetical answer first, embeds it, and uses that embedding for retrieval. The hypothetical answer bridges the vocabulary gap between questions and document passages.',
  },
]

export function getStrategyById(id: string): StrategyMeta | undefined {
  return strategies.find((s) => s.id === id)
}

export function getStrategiesByCategory(category: StrategyCategory): StrategyMeta[] {
  return strategies.filter((s) => s.category === category)
}

export function getAdjacentStrategies(id: string): { prev?: StrategyMeta; next?: StrategyMeta } {
  const idx = strategies.findIndex((s) => s.id === id)
  return {
    prev: idx > 0 ? strategies[idx - 1] : undefined,
    next: idx < strategies.length - 1 ? strategies[idx + 1] : undefined,
  }
}
