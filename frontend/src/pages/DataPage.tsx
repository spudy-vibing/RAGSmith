import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Database, FileText, Building2, ChevronLeft, ChevronRight, ExternalLink } from 'lucide-react'
import { listDocuments, getDashboardStats } from '@/lib/api'
import { cn } from '@/lib/utils'

const FILING_TYPES = ['', '10-K', '10-Q', '8-K'] as const

function FilingBadge({ type }: { type: string }) {
  const colors: Record<string, string> = {
    '10-K': 'bg-blue-100 text-blue-800',
    '10-Q': 'bg-purple-100 text-purple-800',
    '8-K': 'bg-orange-100 text-orange-800',
  }
  return (
    <span className={cn('px-2 py-0.5 rounded text-xs font-medium', colors[type] || 'bg-muted text-muted-foreground')}>
      {type}
    </span>
  )
}

function formatBytes(bytes?: number) {
  if (!bytes) return '-'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function DataPage() {
  const [page, setPage] = useState(1)
  const [ticker, setTicker] = useState('')
  const [filingType, setFilingType] = useState('')
  const pageSize = 15

  const { data, isLoading } = useQuery({
    queryKey: ['documents', page, ticker, filingType],
    queryFn: () => listDocuments(page, pageSize, ticker || undefined, filingType || undefined),
  })

  const { data: stats } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: getDashboardStats,
  })

  const docs = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.pages || 0

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Data Explorer</h1>
        <p className="text-muted-foreground">
          Browse ingested SEC filings and their chunks
        </p>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="bg-card border rounded-lg p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-100 rounded-lg">
              <FileText className="h-5 w-5 text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold">{total}</p>
              <p className="text-sm text-muted-foreground">Total Filings</p>
            </div>
          </div>
        </div>
        <div className="bg-card border rounded-lg p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-green-100 rounded-lg">
              <Building2 className="h-5 w-5 text-green-600" />
            </div>
            <div>
              <p className="text-2xl font-bold">{stats?.companies ?? '-'}</p>
              <p className="text-sm text-muted-foreground">Companies</p>
            </div>
          </div>
        </div>
        <div className="bg-card border rounded-lg p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-purple-100 rounded-lg">
              <Database className="h-5 w-5 text-purple-600" />
            </div>
            <div>
              <p className="text-2xl font-bold">
                {docs.reduce((sum, d) => sum + (d.chunk_count || 0), 0)}
              </p>
              <p className="text-sm text-muted-foreground">Chunks (this page)</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4 mb-6">
        <div>
          <label className="text-xs font-medium text-muted-foreground block mb-1">Ticker</label>
          <input
            type="text"
            placeholder="e.g. AAPL"
            value={ticker}
            onChange={(e) => { setTicker(e.target.value.toUpperCase()); setPage(1) }}
            className="px-3 py-1.5 border rounded-md text-sm bg-background w-28"
          />
        </div>
        <div>
          <label className="text-xs font-medium text-muted-foreground block mb-1">Filing Type</label>
          <select
            value={filingType}
            onChange={(e) => { setFilingType(e.target.value); setPage(1) }}
            className="px-3 py-1.5 border rounded-md text-sm bg-background"
          >
            <option value="">All Types</option>
            {FILING_TYPES.filter(Boolean).map(t => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
        </div>
        {(ticker || filingType) && (
          <button
            onClick={() => { setTicker(''); setFilingType(''); setPage(1) }}
            className="self-end px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors"
          >
            Clear filters
          </button>
        )}
      </div>

      {/* Documents table */}
      <div className="bg-card border rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b bg-muted/50">
                <th className="text-left px-4 py-3 font-medium">Company</th>
                <th className="text-left px-4 py-3 font-medium">Ticker</th>
                <th className="text-left px-4 py-3 font-medium">Type</th>
                <th className="text-left px-4 py-3 font-medium">Filing Date</th>
                <th className="text-right px-4 py-3 font-medium">Chunks</th>
                <th className="text-right px-4 py-3 font-medium">Size</th>
                <th className="text-center px-4 py-3 font-medium">Link</th>
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i} className="border-b">
                    <td colSpan={7} className="px-4 py-3">
                      <div className="h-4 bg-muted rounded animate-pulse" />
                    </td>
                  </tr>
                ))
              ) : docs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-muted-foreground">
                    No documents found
                  </td>
                </tr>
              ) : (
                docs.map((doc) => (
                  <tr key={doc.id} className="border-b hover:bg-muted/30 transition-colors">
                    <td className="px-4 py-3 font-medium">{doc.company_name}</td>
                    <td className="px-4 py-3 font-mono text-xs">{doc.ticker}</td>
                    <td className="px-4 py-3"><FilingBadge type={doc.filing_type} /></td>
                    <td className="px-4 py-3 text-muted-foreground">{doc.filing_date}</td>
                    <td className="px-4 py-3 text-right">{doc.chunk_count}</td>
                    <td className="px-4 py-3 text-right text-muted-foreground">{formatBytes(doc.file_size)}</td>
                    <td className="px-4 py-3 text-center">
                      {doc.url && (
                        <a
                          href={doc.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center text-primary hover:text-primary/80"
                        >
                          <ExternalLink className="h-4 w-4" />
                        </a>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t bg-muted/30">
            <p className="text-sm text-muted-foreground">
              Showing {(page - 1) * pageSize + 1}-{Math.min(page * pageSize, total)} of {total}
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page <= 1}
                className="p-1 rounded hover:bg-muted disabled:opacity-30"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="text-sm px-2">
                Page {page} of {totalPages}
              </span>
              <button
                onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                disabled={page >= totalPages}
                className="p-1 rounded hover:bg-muted disabled:opacity-30"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
