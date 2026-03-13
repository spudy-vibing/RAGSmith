import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || ''

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Types
export interface Strategy {
  name: string
  display_name: string
  description: string
  category: string
  requires_neo4j: boolean
  estimated_cost_multiplier: number
}

export interface RetrievedChunk {
  chunk_id: string
  text: string
  score: number
  document_id?: string
  section?: string
  metadata?: Record<string, unknown>
}

export interface StrategyResult {
  id: string
  strategy_name: string
  answer?: string
  retrieved_chunks?: RetrievedChunk[]
  metrics?: Record<string, number>
  execution_time?: number
  token_usage?: { input: number; output: number; total: number }
  cost?: number
  status: 'success' | 'error' | 'timeout'
  error_message?: string
  debug_info?: Record<string, unknown>
}

export interface TestResponse {
  id: string
  test_type: 'single' | 'batch'
  query: string
  strategies: string[]
  status: 'pending' | 'running' | 'completed' | 'failed'
  results: StrategyResult[]
  created_at: string
}

export interface Document {
  id: string
  company_name: string
  ticker: string
  cik: string
  filing_type: string
  filing_date: string
  period_of_report?: string
  accession_number: string
  url: string
  sections?: Record<string, string>
  file_size?: number
  chunk_count: number
  created_at: string
  updated_at: string
}

// API functions
export async function listStrategies(): Promise<Strategy[]> {
  const response = await api.get('/strategies')
  return response.data.strategies
}

export async function runSingleTest(
  query: string,
  strategies: string[]
): Promise<TestResponse> {
  const response = await api.post('/tests/single', { query, strategies })
  return response.data
}

export async function getTest(testId: string): Promise<TestResponse> {
  const response = await api.get(`/tests/${testId}`)
  return response.data
}

export async function listDocuments(
  page = 1,
  pageSize = 20,
  ticker?: string,
  filingType?: string,
): Promise<{
  items: Document[]
  total: number
  page: number
  pages: number
}> {
  const params: Record<string, string | number> = { page, page_size: pageSize }
  if (ticker) params.ticker = ticker
  if (filingType) params.filing_type = filingType
  const response = await api.get('/documents', { params })
  return response.data
}

export interface DashboardStats {
  documents: number
  companies: number
  tests_run: number
  strategies: number
  avg_latency: number | null
}

export async function getDashboardStats(): Promise<DashboardStats> {
  const response = await api.get('/tests/stats/summary')
  return response.data
}

export async function listTests(page = 1, pageSize = 20): Promise<{
  items: TestResponse[]
  total: number
  page: number
  pages: number
}> {
  const response = await api.get('/tests', { params: { page, page_size: pageSize } })
  return response.data
}

// Batch testing
export interface BatchTestSummary {
  batch_id: string
  total_queries: number
  strategies: string[]
  test_ids: string[]
  status: string
}

export interface BatchTestResponse {
  batch_id: string
  total_queries: number
  completed: number
  failed: number
  strategies: string[]
  tests: TestResponse[]
}

export async function runBatchTest(
  queries: string[],
  strategies: string[],
): Promise<BatchTestSummary> {
  const response = await api.post('/tests/batch', { queries, strategies })
  return response.data
}

export async function getBatch(batchId: string): Promise<BatchTestResponse> {
  const response = await api.get(`/tests/batch/${batchId}`)
  return response.data
}

// Analytics
export interface StrategyPerformance {
  strategy: string
  avg_latency: number
  avg_faithfulness: number | null
  avg_relevancy: number | null
  total_runs: number
  success_rate: number
}

export interface AnalyticsData {
  strategy_performance: StrategyPerformance[]
  test_history: { date: string; count: number }[]
}

export async function getAnalytics(): Promise<AnalyticsData> {
  const response = await api.get('/tests/stats/analytics')
  return response.data
}

// Export
export function getExportUrl(testId: string, format: 'csv' | 'json'): string {
  return `${api.defaults.baseURL}/tests/${testId}/export?format=${format}`
}
