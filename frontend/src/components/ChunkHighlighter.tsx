import type { RetrievedChunk } from '@/lib/api'
import { cn } from '@/lib/utils'

interface ChunkHighlighterProps {
  chunks: RetrievedChunk[]
  strategyName: string
}

function scoreColor(score: number, max: number): string {
  const normalized = Math.max(0, Math.min(1, score / max))
  if (normalized >= 0.7) return 'bg-green-500'
  if (normalized >= 0.4) return 'bg-yellow-500'
  return 'bg-red-500'
}

function scoreTextColor(score: number, max: number): string {
  const normalized = Math.max(0, Math.min(1, score / max))
  if (normalized >= 0.7) return 'text-green-700'
  if (normalized >= 0.4) return 'text-yellow-700'
  return 'text-red-700'
}

/**
 * Enhanced chunk display with score bar visualization.
 * - For reranking: shows original_score vs rerank_score side-by-side
 * - For semantic_chunking: shows group indicators
 * - For all strategies: colored score bars by relevance intensity
 */
export function ChunkHighlighter({ chunks, strategyName }: ChunkHighlighterProps) {
  const isReranking = strategyName === 'reranking'
  const isSemanticChunking = strategyName === 'semantic_chunking'

  // Find max score for normalization
  const maxScore = Math.max(...chunks.map(c => c.score), 0.001)

  // Group chunks by semantic group if applicable
  const groupMap = new Map<number, RetrievedChunk[]>()
  if (isSemanticChunking) {
    chunks.forEach(chunk => {
      const groupSize = (chunk.metadata?.group_size as number) ?? 1
      if (groupSize > 1) {
        const key = chunk.chunk_id.hashCode?.() ?? chunks.indexOf(chunk)
        const existing = groupMap.get(key) || []
        existing.push(chunk)
        groupMap.set(key, existing)
      }
    })
  }

  return (
    <div className="space-y-3">
      {chunks.map((chunk, idx) => {
        const originalScore = chunk.metadata?.original_score as number | undefined
        const rerankScore = chunk.metadata?.rerank_score as number | undefined
        const groupSize = chunk.metadata?.group_size as number | undefined
        const barWidth = Math.max(5, (chunk.score / maxScore) * 100)

        return (
          <div key={chunk.chunk_id} className="p-3 bg-muted/30 rounded border text-sm">
            {/* Header with scores */}
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <span className="font-medium text-xs">Chunk {idx + 1}</span>
                {isSemanticChunking && groupSize && groupSize > 1 && (
                  <span className="text-xs bg-purple-100 text-purple-700 px-1.5 py-0.5 rounded">
                    {groupSize} chunks merged
                  </span>
                )}
              </div>
              <span className={cn('text-xs font-mono font-medium', scoreTextColor(chunk.score, maxScore))}>
                {chunk.score.toFixed(3)}
              </span>
            </div>

            {/* Score bar */}
            <div className="mb-2">
              {isReranking && originalScore !== undefined ? (
                // Side-by-side bars for reranking
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-muted-foreground w-14 shrink-0">Original</span>
                    <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gray-400 rounded-full transition-all"
                        style={{ width: `${Math.max(5, (originalScore / maxScore) * 100)}%` }}
                      />
                    </div>
                    <span className="text-[10px] text-muted-foreground font-mono w-12 text-right">
                      {originalScore.toFixed(3)}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-muted-foreground w-14 shrink-0">Reranked</span>
                    <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                      <div
                        className={cn('h-full rounded-full transition-all', scoreColor(chunk.score, maxScore))}
                        style={{ width: `${barWidth}%` }}
                      />
                    </div>
                    <span className="text-[10px] text-muted-foreground font-mono w-12 text-right">
                      {(rerankScore ?? chunk.score).toFixed(3)}
                    </span>
                  </div>
                </div>
              ) : (
                // Single score bar for other strategies
                <div className="flex items-center gap-2">
                  <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                    <div
                      className={cn('h-full rounded-full transition-all', scoreColor(chunk.score, maxScore))}
                      style={{ width: `${barWidth}%` }}
                    />
                  </div>
                </div>
              )}
            </div>

            {/* Chunk text */}
            <p className="text-sm whitespace-pre-wrap line-clamp-4 text-muted-foreground">
              {chunk.text}
            </p>
            {chunk.section && (
              <div className="mt-2 text-xs text-muted-foreground">
                Section: {chunk.section}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}

/**
 * Check if chunks have enhanced metadata worth displaying with ChunkHighlighter.
 */
export function hasEnhancedMetadata(chunks: RetrievedChunk[], strategyName: string): boolean {
  if (strategyName === 'reranking') {
    return chunks.some(c => c.metadata?.original_score !== undefined)
  }
  if (strategyName === 'semantic_chunking') {
    return chunks.some(c => c.metadata?.group_size !== undefined)
  }
  // Multi-query has rrf_score in metadata
  if (strategyName === 'multi_query') {
    return chunks.some(c => c.metadata?.rrf_score !== undefined)
  }
  return false
}
