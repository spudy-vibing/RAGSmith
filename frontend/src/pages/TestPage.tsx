import { useState, useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Play, Loader2, Download } from 'lucide-react'
import { QueryInput } from '@/components/QueryInput'
import { StrategySelector } from '@/components/StrategySelector'
import { ResultCard } from '@/components/ResultCard'
import { listStrategies, runSingleTest, getTest, getExportUrl } from '@/lib/api'
import { useTestProgress } from '@/hooks/useTestProgress'
import { useTestStore } from '@/stores/testStore'

export function TestPage() {
  const [query, setQuery] = useState('')
  const [selectedStrategies, setSelectedStrategies] = useState<string[]>(['naive'])
  const { currentTest: testResult, setCurrentTest: setTestResult } = useTestStore()
  const queryClient = useQueryClient()
  const testResultRef = useRef(testResult)
  testResultRef.current = testResult

  const { progress, subscribeToTest } = useTestProgress({
    onTestComplete: async () => {
      // Fetch final results when test completes
      if (testResultRef.current?.id) {
        const finalResult = await getTest(testResultRef.current.id)
        setTestResult(finalResult)
        queryClient.invalidateQueries({ queryKey: ['tests'] })
      }
    },
  })

  // Polling fallback: if WebSocket misses events, poll every 10s
  const isRunningForPoll = testResult !== null && testResult.status !== 'completed' && testResult.status !== 'failed'
  useEffect(() => {
    if (!isRunningForPoll || !testResult?.id) return

    const testId = testResult.id
    const interval = setInterval(async () => {
      try {
        const result = await getTest(testId)
        if (result.status === 'completed' || result.status === 'failed') {
          setTestResult(result)
          queryClient.invalidateQueries({ queryKey: ['tests'] })
        }
      } catch {
        // ignore polling errors
      }
    }, 10000)

    // Safety timeout: auto-clear after 10 minutes
    const safety = setTimeout(() => {
      if (testResultRef.current?.id === testId && testResultRef.current?.status !== 'completed') {
        setTestResult({ ...testResultRef.current!, status: 'failed' as const })
      }
    }, 600000)

    return () => {
      clearInterval(interval)
      clearTimeout(safety)
    }
  }, [isRunningForPoll, testResult?.id, setTestResult, queryClient])

  const { data: strategies } = useQuery({
    queryKey: ['strategies'],
    queryFn: listStrategies,
  })

  const runTestMutation = useMutation({
    mutationFn: () => runSingleTest(query, selectedStrategies),
    onSuccess: (data) => {
      setTestResult(data)
      // Subscribe to WebSocket for progress updates
      subscribeToTest(data.id)
    },
  })

  const handleRunTest = () => {
    if (query.trim() && selectedStrategies.length > 0) {
      runTestMutation.mutate()
    }
  }

  const toggleStrategy = (name: string) => {
    setSelectedStrategies((prev) =>
      prev.includes(name)
        ? prev.filter((s) => s !== name)
        : [...prev, name]
    )
  }

  const isRunning = runTestMutation.isPending ||
    (testResult !== null && testResult.status !== 'completed' && testResult.status !== 'failed')

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Test Query</h1>
        <p className="text-muted-foreground">
          Run a single query across selected RAG strategies
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left column - Query input and controls */}
        <div className="lg:col-span-1 space-y-6">
          <QueryInput
            value={query}
            onChange={setQuery}
            placeholder="Enter your question about SEC filings..."
          />

          <StrategySelector
            strategies={strategies || []}
            selected={selectedStrategies}
            onToggle={toggleStrategy}
          />

          <button
            onClick={handleRunTest}
            disabled={!query.trim() || selectedStrategies.length === 0 || isRunning}
            className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-primary text-primary-foreground rounded-lg font-medium disabled:opacity-50 disabled:cursor-not-allowed hover:bg-primary/90 transition-colors"
          >
            {isRunning ? (
              <>
                <Loader2 className="h-5 w-5 animate-spin" />
                Running...
              </>
            ) : (
              <>
                <Play className="h-5 w-5" />
                Run Test
              </>
            )}
          </button>

          {runTestMutation.isError && (
            <div className="p-4 bg-destructive/10 text-destructive rounded-lg">
              Error: {runTestMutation.error.message}
            </div>
          )}
        </div>

        {/* Right column - Results */}
        <div className="lg:col-span-2">
          {/* Progress bar */}
          {isRunning && progress && (
            <div className="mb-4 bg-muted/30 rounded-lg p-4 border">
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
                  style={{ width: `${progress.total ? (progress.completed / progress.total) * 100 : 0}%` }}
                />
              </div>
              {progress.currentStrategy && (
                <p className="text-xs text-muted-foreground mt-2">
                  Completed: {progress.currentStrategy}
                </p>
              )}
            </div>
          )}

          {testResult && testResult.results.length > 0 ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-semibold">Results</h2>
                <div className="flex items-center gap-2">
                  {testResult.status === 'completed' && (
                    <a
                      href={getExportUrl(testResult.id, 'csv')}
                      className="flex items-center gap-1 px-3 py-1 text-sm rounded-md border hover:bg-accent transition-colors"
                    >
                      <Download className="h-3 w-3" />
                      CSV
                    </a>
                  )}
                  <span className={`px-3 py-1 text-sm rounded-full ${
                    testResult.status === 'completed'
                      ? 'bg-green-100 text-green-800'
                      : testResult.status === 'failed'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-yellow-100 text-yellow-800'
                  }`}>
                    {testResult.status}
                  </span>
                </div>
              </div>

              {testResult.results.map((result) => (
                <ResultCard key={result.id} result={result} />
              ))}
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 bg-card border rounded-lg">
              <p className="text-muted-foreground">
                {isRunning
                  ? 'Waiting for results...'
                  : 'Enter a query and select strategies to see results'}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
