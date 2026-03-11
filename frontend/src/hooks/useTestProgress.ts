import { useEffect, useRef, useState, useCallback } from 'react'

interface TestProgress {
  event: string
  testId: string
  data: {
    query?: string
    strategies?: string[]
    total?: number
    completed?: number
    strategy_name?: string
    status?: string
    execution_time?: number
  }
}

interface UseTestProgressOptions {
  onStrategyComplete?: (data: TestProgress['data']) => void
  onTestComplete?: (data: TestProgress['data']) => void
  onTestStarted?: (data: TestProgress['data']) => void
  onError?: (error: Error) => void
}

export function useTestProgress(options: UseTestProgressOptions = {}) {
  const [isConnected, setIsConnected] = useState(false)
  const [progress, setProgress] = useState<{
    completed: number
    total: number
    currentStrategy?: string
  } | null>(null)

  const wsRef = useRef<WebSocket | null>(null)
  const subscribedTestRef = useRef<string | null>(null)
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const optionsRef = useRef(options)
  const mountedRef = useRef(false)
  optionsRef.current = options

  const cleanupWs = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
      reconnectTimeoutRef.current = null
    }
    if (wsRef.current) {
      // Remove handlers before closing to prevent onclose from triggering reconnect
      wsRef.current.onopen = null
      wsRef.current.onclose = null
      wsRef.current.onerror = null
      wsRef.current.onmessage = null
      wsRef.current.close()
      wsRef.current = null
    }
  }, [])

  const connect = useCallback(() => {
    // Don't connect if not mounted
    if (!mountedRef.current) return

    // Clean up any existing connection first
    cleanupWs()

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    // In dev, the frontend runs on port 3000 but the API is on port 8000
    const apiUrl = import.meta.env.VITE_API_URL
    const wsHost = apiUrl
      ? new URL(apiUrl).host
      : window.location.host
    const wsUrl = `${protocol}//${wsHost}/ws/tests`

    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      if (!mountedRef.current) {
        ws.close()
        return
      }
      setIsConnected(true)
      if (subscribedTestRef.current) {
        ws.send(JSON.stringify({
          action: 'subscribe',
          test_id: subscribedTestRef.current,
        }))
      }
    }

    ws.onclose = () => {
      if (!mountedRef.current) return
      setIsConnected(false)
      // Reconnect after delay
      reconnectTimeoutRef.current = setTimeout(() => {
        if (mountedRef.current) {
          connect()
        }
      }, 3000)
    }

    ws.onerror = (error) => {
      if (!mountedRef.current) return
      console.error('WebSocket error:', error)
      optionsRef.current.onError?.(new Error('WebSocket connection error'))
    }

    ws.onmessage = (event) => {
      if (!mountedRef.current) return
      try {
        const message: TestProgress = JSON.parse(event.data)

        switch (message.event) {
          case 'test.started':
            setProgress({
              completed: 0,
              total: message.data.total || 0,
            })
            optionsRef.current.onTestStarted?.(message.data)
            break

          case 'strategy.complete':
            setProgress((prev) => ({
              completed: message.data.completed || (prev?.completed || 0) + 1,
              total: message.data.total || prev?.total || 0,
              currentStrategy: message.data.strategy_name,
            }))
            optionsRef.current.onStrategyComplete?.(message.data)
            break

          case 'test.complete':
            setProgress(null)
            optionsRef.current.onTestComplete?.(message.data)
            break

          case 'test.error':
            setProgress(null)
            optionsRef.current.onError?.(new Error(message.data.status || 'Test failed'))
            break

          case 'subscribed':
            break

          case 'batch.query_complete':
            setProgress({
              completed: message.data.completed || 0,
              total: message.data.total || 0,
            })
            optionsRef.current.onStrategyComplete?.(message.data)
            break

          case 'batch.complete':
            setProgress(null)
            optionsRef.current.onTestComplete?.(message.data)
            break

          case 'pong':
            break
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error)
      }
    }

    wsRef.current = ws
  }, [cleanupWs])

  const subscribeToTest = useCallback((testId: string) => {
    subscribedTestRef.current = testId
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        action: 'subscribe',
        test_id: testId,
      }))
    }
  }, [])

  const unsubscribeFromTest = useCallback((testId: string) => {
    if (subscribedTestRef.current === testId) {
      subscribedTestRef.current = null
    }
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        action: 'unsubscribe',
        test_id: testId,
      }))
    }
    setProgress(null)
  }, [])

  // Connect on mount, disconnect on unmount
  useEffect(() => {
    mountedRef.current = true
    connect()

    return () => {
      mountedRef.current = false
      cleanupWs()
      setIsConnected(false)
    }
  }, [connect, cleanupWs])

  // Heartbeat
  useEffect(() => {
    const interval = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ action: 'ping' }))
      }
    }, 30000)

    return () => clearInterval(interval)
  }, [])

  return {
    isConnected,
    progress,
    subscribeToTest,
    unsubscribeFromTest,
    connect,
    disconnect: cleanupWs,
  }
}
