// Re-export types from api
export type {
  Strategy,
  RetrievedChunk,
  StrategyResult,
  TestResponse,
} from '@/lib/api'

// Additional frontend types
import type { RetrievedChunk as RC } from '@/lib/api'

export interface ChunkWithHighlight extends RC {
  highlightedText?: string
}

export interface TestConfig {
  strategies: string[]
  parameters?: Record<string, Record<string, unknown>>
}
