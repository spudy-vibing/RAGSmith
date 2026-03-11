import { useState, useCallback, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Play, RotateCcw, Loader2 } from 'lucide-react'
import { QueryInput } from '@/components/QueryInput'
import { StrategySelector } from '@/components/StrategySelector'
import { ComparisonGrid } from '@/components/ComparisonGrid'
import { listStrategies, runSingleTest, getTest } from '@/lib/api'
import { useTestProgress } from '@/hooks/useTestProgress'
import { useTestStore } from '@/stores/testStore'
import { cn } from '@/lib/utils'

export function ComparePage() {
  const {
    comparisonQuery,
    comparisonResults: results,
    setComparisonQuery,
    setComparisonResults: setResults,
    resetComparison,
  } = useTestStore()
  const [query, setQuery] = useState(comparisonQuery)
  const [selectedStrategies, setSelectedStrategies] = useState<string[]>(['naive', 'hybrid'])
  const [activeTestId, setActiveTestId] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const activeTestIdRef = useRef(activeTestId)
  activeTestIdRef.current = activeTestId

  const { progress, subscribeToTest } = useTestProgress({
    onTestComplete: async () => {
      if (activeTestIdRef.current) {
        const finalResult = await getTest(activeTestIdRef.current)
        setResults(finalResult.results)
        setComparisonQuery(query)
        setActiveTestId(null)
        queryClient.invalidateQueries({ queryKey: ['tests'] })
      }
    },
    onError: () => {
      setActiveTestId(null)
    },
  })

  // Polling fallback: if WebSocket misses the completion event, poll every 10s
  useEffect(() => {
    if (!activeTestId) return

    const interval = setInterval(async () => {
      try {
        const test = await getTest(activeTestId)
        if (test.status === 'completed' || test.status === 'failed') {
          if (test.status === 'completed' && test.results.length > 0) {
            setResults(test.results)
            setComparisonQuery(query)
          }
          setActiveTestId(null)
          queryClient.invalidateQueries({ queryKey: ['tests'] })
        }
      } catch {
        // ignore polling errors
      }
    }, 10000)

    // Safety timeout: auto-clear after 10 minutes no matter what
    const safety = setTimeout(() => {
      setActiveTestId(null)
    }, 600000)

    return () => {
      clearInterval(interval)
      clearTimeout(safety)
    }
  }, [activeTestId, query, setResults, setComparisonQuery, queryClient])

  // Fetch available strategies
  const { data: strategies = [] } = useQuery({
    queryKey: ['strategies'],
    queryFn: listStrategies,
  })

  // Run comparison mutation
  const runComparison = useMutation({
    mutationFn: () => runSingleTest(query, selectedStrategies),
    onSuccess: (data) => {
      setActiveTestId(data.id)
      subscribeToTest(data.id)
    },
    onError: (error: Error) => {
      console.error('Failed to run comparison:', error)
    },
  })

  const isRunning = runComparison.isPending || activeTestId !== null

  // Toggle strategy selection
  const toggleStrategy = useCallback((name: string) => {
    setSelectedStrategies((prev) =>
      prev.includes(name)
        ? prev.filter((s) => s !== name)
        : prev.length < 6
        ? [...prev, name]
        : prev
    )
  }, [])

  // Reset comparison
  const handleReset = useCallback(() => {
    resetComparison()
    setQuery('')
    setActiveTestId(null)
  }, [resetComparison])

  // Handle form submit
  const handleSubmit = useCallback(() => {
    if (query.trim() && selectedStrategies.length > 0) {
      resetComparison()
      setActiveTestId(null)
      runComparison.mutate()
    }
  }, [query, selectedStrategies, runComparison, resetComparison])

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Compare Strategies</h1>
        <p className="text-muted-foreground">
          Run the same query across multiple RAG strategies and compare results side-by-side
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Left panel - Query & Strategy Selection */}
        <div className="lg:col-span-1 space-y-6">
          {/* Query Input */}
          <div className="bg-card border rounded-lg p-4">
            <QueryInput
              value={query}
              onChange={setQuery}
              placeholder="Ask a question about SEC filings..."
            />
          </div>

          {/* Strategy Selector */}
          <div className="bg-card border rounded-lg p-4">
            <StrategySelector
              strategies={strategies}
              selected={selectedStrategies}
              onToggle={toggleStrategy}
            />
            {selectedStrategies.length >= 6 && (
              <p className="text-xs text-muted-foreground mt-2">
                Maximum 6 strategies allowed
              </p>
            )}
          </div>

          {/* Action buttons */}
          <div className="flex gap-2">
            <button
              onClick={handleSubmit}
              disabled={isRunning || !query.trim() || selectedStrategies.length === 0}
              className={cn(
                'flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-md font-medium transition-colors',
                isRunning || !query.trim() || selectedStrategies.length === 0
                  ? 'bg-primary/50 text-primary-foreground/50 cursor-not-allowed'
                  : 'bg-primary text-primary-foreground hover:bg-primary/90'
              )}
            >
              {isRunning ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Running {selectedStrategies.length} strategies...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" />
                  Run Comparison
                </>
              )}
            </button>

            {results.length > 0 && (
              <button
                onClick={handleReset}
                disabled={isRunning}
                className="px-4 py-3 rounded-md border hover:bg-accent transition-colors"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
            )}
          </div>

          {runComparison.isError && (
            <div className="p-3 bg-destructive/10 text-destructive rounded-lg text-sm">
              Error: {runComparison.error.message}
            </div>
          )}
        </div>

        {/* Right panel - Results */}
        <div className="lg:col-span-3">
          <ComparisonGrid
            results={results}
            isLoading={isRunning}
            progress={progress ?? undefined}
          />
        </div>
      </div>
    </div>
  )
}
