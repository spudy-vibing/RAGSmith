import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Play, Loader2, Download, Eye } from 'lucide-react'
import { StrategySelector } from '@/components/StrategySelector'
import { listStrategies, runBatchTest, getBatch, getExportUrl } from '@/lib/api'
import type { BatchTestResponse } from '@/lib/api'
import { useTestProgress } from '@/hooks/useTestProgress'
import { cn } from '@/lib/utils'

export function BatchPage() {
  const [queriesText, setQueriesText] = useState('')
  const [selectedStrategies, setSelectedStrategies] = useState<string[]>(['naive', 'hybrid'])
  const [activeBatchId, setActiveBatchId] = useState<string | null>(null)
  const [batchProgress, setBatchProgress] = useState<{ completed: number; total: number } | null>(null)
  const queryClient = useQueryClient()

  const { subscribeToTest } = useTestProgress({
    onTestComplete: () => {
      // Individual query completed — refetch batch data
      if (activeBatchId) {
        queryClient.invalidateQueries({ queryKey: ['batch', activeBatchId] })
      }
    },
  })

  // Fetch available strategies
  const { data: strategies = [] } = useQuery({
    queryKey: ['strategies'],
    queryFn: listStrategies,
  })

  // Fetch batch results when we have an active batch
  const { data: batchData } = useQuery({
    queryKey: ['batch', activeBatchId],
    queryFn: () => getBatch(activeBatchId!),
    enabled: !!activeBatchId,
    refetchInterval: activeBatchId && batchProgress ? 3000 : false,
  })

  // Stop polling when batch is done
  const isBatchDone = batchData && batchData.completed + batchData.failed >= batchData.total_queries

  // Run batch mutation
  const runBatch = useMutation({
    mutationFn: () => {
      const queries = queriesText
        .split('\n')
        .map((q) => q.trim())
        .filter((q) => q.length > 0)
      return runBatchTest(queries, selectedStrategies)
    },
    onSuccess: (data) => {
      setActiveBatchId(data.batch_id)
      setBatchProgress({ completed: 0, total: data.total_queries })
      // Subscribe to the batch_id for batch-level events
      subscribeToTest(data.batch_id)
    },
  })

  const isRunning = runBatch.isPending || (activeBatchId !== null && !isBatchDone)

  const toggleStrategy = useCallback((name: string) => {
    setSelectedStrategies((prev) =>
      prev.includes(name)
        ? prev.filter((s) => s !== name)
        : prev.length < 6
        ? [...prev, name]
        : prev
    )
  }, [])

  const queryCount = queriesText
    .split('\n')
    .map((q) => q.trim())
    .filter((q) => q.length > 0).length

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Batch Testing</h1>
        <p className="text-muted-foreground">
          Run multiple queries at once across selected strategies
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left panel - Input */}
        <div className="lg:col-span-1 space-y-6">
          {/* Query textarea */}
          <div className="bg-card border rounded-lg p-4">
            <label className="text-sm font-medium mb-2 block">
              Queries (one per line)
            </label>
            <textarea
              value={queriesText}
              onChange={(e) => setQueriesText(e.target.value)}
              placeholder={"What are Apple's main risk factors?\nWhat is Microsoft's revenue for 2024?\nDescribe Tesla's business strategy..."}
              rows={8}
              className="w-full bg-background border rounded-md p-3 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary/50"
              disabled={isRunning}
            />
            <p className="text-xs text-muted-foreground mt-1">
              {queryCount} {queryCount === 1 ? 'query' : 'queries'}
            </p>
          </div>

          {/* Strategy Selector */}
          <div className="bg-card border rounded-lg p-4">
            <StrategySelector
              strategies={strategies}
              selected={selectedStrategies}
              onToggle={toggleStrategy}
            />
          </div>

          {/* Run button */}
          <button
            onClick={() => runBatch.mutate()}
            disabled={isRunning || queryCount === 0 || selectedStrategies.length === 0}
            className={cn(
              'w-full flex items-center justify-center gap-2 px-4 py-3 rounded-md font-medium transition-colors',
              isRunning || queryCount === 0 || selectedStrategies.length === 0
                ? 'bg-primary/50 text-primary-foreground/50 cursor-not-allowed'
                : 'bg-primary text-primary-foreground hover:bg-primary/90'
            )}
          >
            {isRunning ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Running batch...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Run {queryCount} {queryCount === 1 ? 'Query' : 'Queries'} x {selectedStrategies.length} Strategies
              </>
            )}
          </button>

          {runBatch.isError && (
            <div className="p-3 bg-destructive/10 text-destructive rounded-lg text-sm">
              Error: {runBatch.error.message}
            </div>
          )}
        </div>

        {/* Right panel - Results */}
        <div className="lg:col-span-2">
          {/* Progress bar */}
          {isRunning && batchData && (
            <div className="bg-card border rounded-lg p-4 mb-6">
              <div className="flex justify-between text-sm mb-2">
                <span>Progress</span>
                <span>{batchData.completed + batchData.failed} / {batchData.total_queries} queries</span>
              </div>
              <div className="w-full bg-muted rounded-full h-3">
                <div
                  className="bg-primary h-3 rounded-full transition-all duration-500"
                  style={{ width: `${((batchData.completed + batchData.failed) / batchData.total_queries) * 100}%` }}
                />
              </div>
            </div>
          )}

          {/* Results table */}
          {batchData ? (
            <BatchResultsTable batch={batchData} />
          ) : (
            <div className="bg-card border rounded-lg p-12 text-center text-muted-foreground">
              Enter queries and run a batch test to see results here.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function BatchResultsTable({ batch }: { batch: BatchTestResponse }) {
  return (
    <div className="bg-card border rounded-lg overflow-hidden">
      <div className="p-4 border-b flex justify-between items-center">
        <h3 className="font-semibold">
          Batch Results ({batch.completed} completed, {batch.failed} failed of {batch.total_queries})
        </h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b bg-muted/50">
              <th className="text-left p-3 text-sm font-medium">Query</th>
              <th className="text-left p-3 text-sm font-medium">Status</th>
              <th className="text-left p-3 text-sm font-medium">Avg Latency</th>
              <th className="text-left p-3 text-sm font-medium">Best Strategy</th>
              <th className="text-right p-3 text-sm font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {batch.tests.map((test) => {
              const successResults = test.results.filter((r) => r.status === 'success')
              const avgLatency = successResults.length
                ? successResults.reduce((sum, r) => sum + (r.execution_time ?? 0), 0) / successResults.length
                : null

              // Find best strategy by faithfulness, then relevancy
              let bestStrategy = ''
              if (successResults.length) {
                const sorted = [...successResults].sort((a, b) => {
                  const aScore = (a.metrics?.faithfulness ?? 0) + (a.metrics?.answer_relevancy ?? 0)
                  const bScore = (b.metrics?.faithfulness ?? 0) + (b.metrics?.answer_relevancy ?? 0)
                  return bScore - aScore
                })
                bestStrategy = sorted[0].strategy_name
              }

              return (
                <tr key={test.id} className="border-b hover:bg-muted/30">
                  <td className="p-3 text-sm max-w-xs truncate" title={test.query}>
                    {test.query}
                  </td>
                  <td className="p-3">
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      test.status === 'completed'
                        ? 'bg-green-100 text-green-800'
                        : test.status === 'failed'
                        ? 'bg-red-100 text-red-800'
                        : test.status === 'running'
                        ? 'bg-blue-100 text-blue-800'
                        : 'bg-yellow-100 text-yellow-800'
                    }`}>
                      {test.status}
                    </span>
                  </td>
                  <td className="p-3 text-sm">
                    {avgLatency != null ? `${avgLatency.toFixed(1)}s` : '-'}
                  </td>
                  <td className="p-3 text-sm font-medium">
                    {bestStrategy || '-'}
                  </td>
                  <td className="p-3 text-right">
                    <div className="flex justify-end gap-1">
                      {test.status === 'completed' && (
                        <>
                          <a
                            href={getExportUrl(test.id, 'csv')}
                            className="p-1.5 rounded hover:bg-muted transition-colors"
                            title="Export CSV"
                          >
                            <Download className="h-4 w-4" />
                          </a>
                          <a
                            href={getExportUrl(test.id, 'json')}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-1.5 rounded hover:bg-muted transition-colors"
                            title="View JSON"
                          >
                            <Eye className="h-4 w-4" />
                          </a>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
