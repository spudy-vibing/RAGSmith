import { Clock, DollarSign, FileText, ChevronDown, ChevronUp, CheckCircle, XCircle, AlertCircle, ShieldCheck, Target, GitBranch } from 'lucide-react'
import { useState } from 'react'
import type { StrategyResult } from '@/lib/api'
import { cn } from '@/lib/utils'
import { ChunkTree } from './ChunkTree'
import { ChunkHighlighter, hasEnhancedMetadata } from './ChunkHighlighter'

interface ComparisonGridProps {
  results: StrategyResult[]
  isLoading?: boolean
  progress?: {
    completed: number
    total: number
    currentStrategy?: string
  }
}

function MetricBadge({
  label,
  value,
  icon: Icon,
  variant = 'default'
}: {
  label: string
  value: string | number
  icon?: React.ElementType
  variant?: 'default' | 'success' | 'warning' | 'muted'
}) {
  const variantStyles = {
    default: 'bg-secondary text-secondary-foreground',
    success: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    warning: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
    muted: 'bg-muted text-muted-foreground',
  }

  return (
    <div className={cn('flex items-center gap-1 px-2 py-1 rounded text-xs', variantStyles[variant])}>
      {Icon && <Icon className="h-3 w-3" />}
      <span className="font-medium">{label}:</span>
      <span>{value}</span>
    </div>
  )
}

function StatusIcon({ status }: { status: string }) {
  switch (status) {
    case 'success':
      return <CheckCircle className="h-4 w-4 text-green-500" />
    case 'error':
      return <XCircle className="h-4 w-4 text-red-500" />
    case 'timeout':
      return <AlertCircle className="h-4 w-4 text-yellow-500" />
    default:
      return null
  }
}

function ResultCard({ result }: { result: StrategyResult }) {
  const [showChunks, setShowChunks] = useState(false)
  const [showTree, setShowTree] = useState(false)
  const chunks = result.retrieved_chunks || []
  const hasParentChild = chunks.some(c => c.metadata?.role === 'parent')

  return (
    <div className="bg-card border rounded-lg overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b bg-muted/30">
        <div className="flex items-center justify-between mb-2">
          <h3 className="font-semibold text-lg">{result.strategy_name}</h3>
          <StatusIcon status={result.status} />
        </div>

        {/* Metrics */}
        <div className="flex flex-wrap gap-2">
          {result.execution_time !== undefined && (
            <MetricBadge
              label="Time"
              value={`${result.execution_time.toFixed(2)}s`}
              icon={Clock}
            />
          )}
          {result.cost !== undefined && (
            <MetricBadge
              label="Cost"
              value={`$${result.cost.toFixed(4)}`}
              icon={DollarSign}
            />
          )}
          {chunks.length > 0 && (
            <MetricBadge
              label="Chunks"
              value={chunks.length}
              icon={FileText}
            />
          )}
          {result.metrics?.faithfulness !== undefined && (
            <MetricBadge
              label="Faith"
              value={`${Math.round(result.metrics.faithfulness * 100)}%`}
              icon={ShieldCheck}
              variant={result.metrics.faithfulness >= 0.7 ? 'success' : result.metrics.faithfulness >= 0.4 ? 'warning' : 'default'}
            />
          )}
          {result.metrics?.answer_relevancy !== undefined && (
            <MetricBadge
              label="Rel"
              value={`${Math.round(result.metrics.answer_relevancy * 100)}%`}
              icon={Target}
              variant={result.metrics.answer_relevancy >= 0.7 ? 'success' : result.metrics.answer_relevancy >= 0.4 ? 'warning' : 'default'}
            />
          )}
        </div>
      </div>

      {/* Answer */}
      <div className="p-4">
        {result.status === 'success' && result.answer ? (
          <div className="prose prose-sm dark:prose-invert max-w-none">
            <p className="whitespace-pre-wrap">{result.answer}</p>
          </div>
        ) : result.status === 'error' ? (
          <div className="text-red-500 text-sm">
            Error: {result.error_message || 'Unknown error'}
          </div>
        ) : result.status === 'timeout' ? (
          <div className="text-yellow-600 text-sm">
            Strategy timed out
          </div>
        ) : (
          <div className="text-muted-foreground text-sm">
            No answer generated
          </div>
        )}
      </div>

      {/* Parent-child tree for parent_document */}
      {hasParentChild && (
        <div className="border-t">
          <button
            onClick={() => setShowTree(!showTree)}
            className="w-full px-4 py-2 flex items-center justify-between text-sm text-muted-foreground hover:bg-muted/50 transition-colors"
          >
            <span className="flex items-center gap-1">
              <GitBranch className="h-4 w-4" />
              Chunk Hierarchy
            </span>
            {showTree ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
          {showTree && (
            <div className="px-4 pb-4 max-h-[400px] overflow-y-auto">
              <ChunkTree chunks={chunks} />
            </div>
          )}
        </div>
      )}

      {/* Chunks toggle */}
      {chunks.length > 0 && (
        <div className="border-t">
          <button
            onClick={() => setShowChunks(!showChunks)}
            className="w-full px-4 py-2 flex items-center justify-between text-sm text-muted-foreground hover:bg-muted/50 transition-colors"
          >
            <span>Retrieved Chunks ({chunks.length})</span>
            {showChunks ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>

          {showChunks && (
            <div className="px-4 pb-4 max-h-[400px] overflow-y-auto">
              {hasEnhancedMetadata(chunks, result.strategy_name) ? (
                <ChunkHighlighter chunks={chunks} strategyName={result.strategy_name} />
              ) : (
                <div className="space-y-3">
                  {chunks.map((chunk, idx) => (
                    <div
                      key={chunk.chunk_id}
                      className="p-3 bg-muted/30 rounded border text-sm"
                    >
                      <div className="flex items-center justify-between mb-2 text-xs text-muted-foreground">
                        <span>Chunk {idx + 1}</span>
                        <span className="font-mono">Score: {chunk.score.toFixed(3)}</span>
                      </div>
                      <p className="text-sm whitespace-pre-wrap line-clamp-4">
                        {chunk.text}
                      </p>
                      {chunk.section && (
                        <div className="mt-2 text-xs text-muted-foreground">
                          Section: {chunk.section}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function LoadingCard({ strategyName }: { strategyName?: string }) {
  return (
    <div className="bg-card border rounded-lg p-4 animate-pulse">
      <div className="flex items-center gap-2 mb-3">
        <div className="h-5 w-5 bg-primary/20 rounded-full animate-spin border-2 border-primary border-t-transparent" />
        <span className="text-sm text-muted-foreground">
          {strategyName ? `Running ${strategyName}...` : 'Running...'}
        </span>
      </div>
      <div className="space-y-2">
        <div className="h-4 bg-muted rounded w-3/4" />
        <div className="h-4 bg-muted rounded w-1/2" />
        <div className="h-4 bg-muted rounded w-5/6" />
      </div>
    </div>
  )
}

export function ComparisonGrid({ results, isLoading, progress }: ComparisonGridProps) {
  if (results.length === 0 && !isLoading) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        <p>Run a comparison to see results here</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Progress indicator */}
      {isLoading && progress && (
        <div className="bg-muted/30 rounded-lg p-4 border">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium">
              Running {progress.total} strategies...
            </span>
            <span className="text-sm text-muted-foreground">
              {progress.completed}/{progress.total} complete
            </span>
          </div>
          <div className="h-2 bg-muted rounded-full overflow-hidden">
            <div
              className="h-full bg-primary transition-all duration-300"
              style={{ width: `${(progress.completed / progress.total) * 100}%` }}
            />
          </div>
          {progress.currentStrategy && (
            <p className="text-xs text-muted-foreground mt-2">
              Currently running: {progress.currentStrategy}
            </p>
          )}
        </div>
      )}

      {/* Results grid */}
      <div className={cn(
        'grid gap-4',
        results.length === 1 ? 'grid-cols-1' :
        results.length === 2 ? 'grid-cols-1 md:grid-cols-2' :
        'grid-cols-1 md:grid-cols-2 lg:grid-cols-3'
      )}>
        {results.map((result) => (
          <ResultCard key={result.id} result={result} />
        ))}

        {/* Loading placeholders for pending strategies */}
        {isLoading && progress && (
          Array.from({ length: progress.total - progress.completed }).map((_, idx) => (
            <LoadingCard key={`loading-${idx}`} />
          ))
        )}
      </div>

      {/* Summary stats */}
      {results.length > 1 && !isLoading && (
        <div className="bg-muted/30 rounded-lg p-4 border">
          <h4 className="font-medium mb-3">Comparison Summary</h4>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 text-sm">
            <div>
              <p className="text-muted-foreground">Fastest</p>
              <p className="font-medium">
                {results
                  .filter(r => r.execution_time !== undefined)
                  .sort((a, b) => (a.execution_time || 0) - (b.execution_time || 0))[0]?.strategy_name || '-'}
              </p>
            </div>
            <div>
              <p className="text-muted-foreground">Cheapest</p>
              <p className="font-medium">
                {results
                  .filter(r => r.cost !== undefined)
                  .sort((a, b) => (a.cost || 0) - (b.cost || 0))[0]?.strategy_name || '-'}
              </p>
            </div>
            <div>
              <p className="text-muted-foreground">Most Chunks</p>
              <p className="font-medium">
                {results
                  .filter(r => r.retrieved_chunks)
                  .sort((a, b) => (b.retrieved_chunks?.length || 0) - (a.retrieved_chunks?.length || 0))[0]?.strategy_name || '-'}
              </p>
            </div>
            <div>
              <p className="text-muted-foreground">Highest Faithfulness</p>
              <p className="font-medium">
                {results
                  .filter(r => r.metrics?.faithfulness !== undefined)
                  .sort((a, b) => (b.metrics?.faithfulness || 0) - (a.metrics?.faithfulness || 0))[0]?.strategy_name || '-'}
              </p>
            </div>
            <div>
              <p className="text-muted-foreground">Highest Relevancy</p>
              <p className="font-medium">
                {results
                  .filter(r => r.metrics?.answer_relevancy !== undefined)
                  .sort((a, b) => (b.metrics?.answer_relevancy || 0) - (a.metrics?.answer_relevancy || 0))[0]?.strategy_name || '-'}
              </p>
            </div>
            <div>
              <p className="text-muted-foreground">Success Rate</p>
              <p className="font-medium">
                {Math.round((results.filter(r => r.status === 'success').length / results.length) * 100)}%
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
