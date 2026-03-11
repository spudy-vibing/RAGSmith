import { create } from 'zustand'
import type { StrategyResult, TestResponse } from '@/lib/api'

interface TestState {
  // Single test state
  currentTest: TestResponse | null
  isRunning: boolean
  error: string | null

  // Comparison state
  comparisonQuery: string
  comparisonResults: StrategyResult[]

  // Actions
  setCurrentTest: (test: TestResponse | null) => void
  setIsRunning: (running: boolean) => void
  setError: (error: string | null) => void
  setComparisonQuery: (query: string) => void
  setComparisonResults: (results: StrategyResult[]) => void
  reset: () => void
  resetComparison: () => void
}

export const useTestStore = create<TestState>((set) => ({
  currentTest: null,
  isRunning: false,
  error: null,
  comparisonQuery: '',
  comparisonResults: [],

  setCurrentTest: (test) => set({ currentTest: test }),
  setIsRunning: (running) => set({ isRunning: running }),
  setError: (error) => set({ error }),
  setComparisonQuery: (query) => set({ comparisonQuery: query }),
  setComparisonResults: (results) => set({ comparisonResults: results }),
  reset: () => set({ currentTest: null, isRunning: false, error: null }),
  resetComparison: () => set({ comparisonQuery: '', comparisonResults: [] }),
}))
