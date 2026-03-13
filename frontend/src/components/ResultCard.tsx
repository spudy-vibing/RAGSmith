import { useState } from 'react'
import { ChevronDown, ChevronUp, Clock, Coins, FileText, AlertCircle, ShieldCheck, Target, Search, GitBranch } from 'lucide-react'
import type { StrategyResult } from '@/lib/api'
import { cn } from '@/lib/utils'
import { ChunkTree } from './ChunkTree'
import { ChunkHighlighter, hasEnhancedMetadata } from './ChunkHighlighter'

interface ResultCardProps {
  result: StrategyResult
}

export function ResultCard({ result }: ResultCardProps) {
  const [expanded, setExpanded] = useState(false)
  const [debugExpanded, setDebugExpanded] = useState(false)
  const [treeExpanded, setTreeExpanded] = useState(false)

  const statusColors = {
    success: 'border-green-500 bg-green-50',
    error: 'border-red-500 bg-red-50',
    timeout: 'border-yellow-500 bg-yellow-50',
  }

  return (
    <div className={cn('border rounded-lg overflow-hidden', statusColors[result.status])}>
      {/* Header */}
      <div className="p-4 bg-card">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <h3 className="font-semibold capitalize">
              {result.strategy_name.replace('_', ' ')}
            </h3>
            <span className={cn(
              'px-2 py-0.5 text-xs rounded-full',
              result.status === 'success' ? 'bg-green-100 text-green-800' :
              result.status === 'error' ? 'bg-red-100 text-red-800' :
              'bg-yellow-100 text-yellow-800'
            )}>
              {result.status}
            </span>
          </div>

          {/* Metrics badges */}
          <div className="flex items-center gap-4 text-sm text-muted-foreground">
            {result.execution_time && (
              <div className="flex items-center gap-1">
                <Clock className="h-4 w-4" />
                {result.execution_time.toFixed(2)}s
              </div>
            )}
            {result.cost && (
              <div className="flex items-center gap-1">
                <Coins className="h-4 w-4" />
                ${result.cost.toFixed(4)}
              </div>
            )}
            {result.retrieved_chunks && (
              <div className="flex items-center gap-1">
                <FileText className="h-4 w-4" />
                {result.retrieved_chunks.length} chunks
              </div>
            )}
          </div>

          {/* Evaluation scores */}
          {result.metrics && (result.metrics.faithfulness !== undefined || result.metrics.answer_relevancy !== undefined) && (
            <div className="flex items-center gap-3 mt-2">
              {result.metrics.faithfulness !== undefined && (
                <div className="flex items-center gap-1 text-sm">
                  <ShieldCheck className="h-4 w-4 text-blue-500" />
                  <span className="text-muted-foreground">Faith:</span>
                  <span className={cn(
                    'font-medium',
                    result.metrics.faithfulness >= 0.7 ? 'text-green-600' :
                    result.metrics.faithfulness >= 0.4 ? 'text-yellow-600' : 'text-red-600'
                  )}>
                    {Math.round(result.metrics.faithfulness * 100)}%
                  </span>
                </div>
              )}
              {result.metrics.answer_relevancy !== undefined && (
                <div className="flex items-center gap-1 text-sm">
                  <Target className="h-4 w-4 text-purple-500" />
                  <span className="text-muted-foreground">Relevancy:</span>
                  <span className={cn(
                    'font-medium',
                    result.metrics.answer_relevancy >= 0.7 ? 'text-green-600' :
                    result.metrics.answer_relevancy >= 0.4 ? 'text-yellow-600' : 'text-red-600'
                  )}>
                    {Math.round(result.metrics.answer_relevancy * 100)}%
                  </span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Answer */}
      <div className="p-4 border-t">
        {result.status === 'success' && result.answer ? (
          <p className="text-sm whitespace-pre-wrap">{result.answer}</p>
        ) : result.status === 'error' ? (
          <div className="flex items-center gap-2 text-destructive">
            <AlertCircle className="h-4 w-4" />
            <p className="text-sm">{result.error_message || 'An error occurred'}</p>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Timeout - no response</p>
        )}
      </div>

      {/* Parent-child tree for parent_document strategy */}
      {result.retrieved_chunks && result.retrieved_chunks.some(c => c.metadata?.role === 'parent') && (
        <>
          <button
            onClick={() => setTreeExpanded(!treeExpanded)}
            className="w-full px-4 py-2 border-t flex items-center justify-between text-sm text-muted-foreground hover:bg-muted/50 transition-colors"
          >
            <span className="flex items-center gap-1">
              <GitBranch className="h-4 w-4" />
              Chunk Hierarchy
            </span>
            {treeExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
          {treeExpanded && (
            <div className="p-4 border-t max-h-80 overflow-y-auto">
              <ChunkTree chunks={result.retrieved_chunks} />
            </div>
          )}
        </>
      )}

      {/* Expandable chunks */}
      {result.retrieved_chunks && result.retrieved_chunks.length > 0 && (
        <>
          <button
            onClick={() => setExpanded(!expanded)}
            className="w-full px-4 py-2 border-t flex items-center justify-between text-sm text-muted-foreground hover:bg-muted/50 transition-colors"
          >
            <span>Retrieved Chunks ({result.retrieved_chunks.length})</span>
            {expanded ? (
              <ChevronUp className="h-4 w-4" />
            ) : (
              <ChevronDown className="h-4 w-4" />
            )}
          </button>

          {expanded && (
            <div className="p-4 border-t max-h-64 overflow-y-auto">
              {hasEnhancedMetadata(result.retrieved_chunks, result.strategy_name) ? (
                <ChunkHighlighter chunks={result.retrieved_chunks} strategyName={result.strategy_name} />
              ) : (
                <div className="space-y-3">
                  {result.retrieved_chunks.map((chunk, index) => (
                    <div
                      key={chunk.chunk_id}
                      className="p-3 bg-muted/50 rounded-md text-sm"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium">Chunk {index + 1}</span>
                        <span className="text-xs text-muted-foreground">
                          Score: {chunk.score.toFixed(3)}
                        </span>
                      </div>
                      <p className="text-muted-foreground line-clamp-3">{chunk.text}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </>
      )}

      {/* Debug info — query variations for multi_query strategy */}
      {result.debug_info && Array.isArray(result.debug_info.query_variations) && (
        <>
          <button
            onClick={() => setDebugExpanded(!debugExpanded)}
            className="w-full px-4 py-2 border-t flex items-center justify-between text-sm text-muted-foreground hover:bg-muted/50 transition-colors"
          >
            <span className="flex items-center gap-1">
              <Search className="h-4 w-4" />
              Query Variations ({(result.debug_info.query_variations as string[]).length})
            </span>
            {debugExpanded ? (
              <ChevronUp className="h-4 w-4" />
            ) : (
              <ChevronDown className="h-4 w-4" />
            )}
          </button>

          {debugExpanded && (
            <div className="p-4 border-t space-y-2">
              {(result.debug_info.query_variations as string[]).map((q, i) => (
                <div
                  key={i}
                  className={cn(
                    'p-2 rounded-md text-sm',
                    i === 0 ? 'bg-blue-50 border border-blue-200' : 'bg-muted/50'
                  )}
                >
                  <span className="text-xs font-medium text-muted-foreground mr-2">
                    {i === 0 ? 'Original' : `Variation ${i}`}:
                  </span>
                  {q}
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
