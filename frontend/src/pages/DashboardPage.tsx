import { useQuery } from '@tanstack/react-query'
import { FileText, FlaskConical, Zap, Clock, Building2 } from 'lucide-react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  LineChart,
  Line,
} from 'recharts'
import { listTests, getDashboardStats, getAnalytics } from '@/lib/api'

function StatCard({
  icon: Icon,
  label,
  value,
  subtext
}: {
  icon: React.ElementType
  label: string
  value: string | number
  subtext?: string
}) {
  return (
    <div className="bg-card border rounded-lg p-6">
      <div className="flex items-center gap-4">
        <div className="p-3 bg-primary/10 rounded-lg">
          <Icon className="h-6 w-6 text-primary" />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          <p className="text-2xl font-bold">{value}</p>
          {subtext && <p className="text-xs text-muted-foreground">{subtext}</p>}
        </div>
      </div>
    </div>
  )
}

export function DashboardPage() {
  const { data: stats } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: getDashboardStats,
  })

  const { data: testsData } = useQuery({
    queryKey: ['tests', 1, 10],
    queryFn: () => listTests(1, 10),
  })

  const { data: analytics } = useQuery({
    queryKey: ['analytics'],
    queryFn: getAnalytics,
  })

  const strategyData = analytics?.strategy_performance ?? []
  const historyData = analytics?.test_history ?? []

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">RAG Strategy Testing Overview</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6 mb-8">
        <StatCard
          icon={FileText}
          label="Documents"
          value={stats?.documents ?? '-'}
          subtext="SEC filings loaded"
        />
        <StatCard
          icon={Building2}
          label="Companies"
          value={stats?.companies ?? '-'}
          subtext="distinct tickers"
        />
        <StatCard
          icon={FlaskConical}
          label="Tests Run"
          value={stats?.tests_run ?? 0}
          subtext="total tests"
        />
        <StatCard
          icon={Zap}
          label="Strategies"
          value={stats?.strategies ?? 12}
          subtext="available"
        />
        <StatCard
          icon={Clock}
          label="Avg Latency"
          value={stats?.avg_latency != null ? `${stats.avg_latency}s` : '-'}
          subtext="per query"
        />
      </div>

      {/* Charts Row */}
      {strategyData.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Strategy Comparison - Bar Chart */}
          <div className="bg-card border rounded-lg p-6">
            <h2 className="text-lg font-semibold mb-4">Strategy Comparison</h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={strategyData}>
                <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                <XAxis dataKey="strategy" tick={{ fontSize: 12 }} angle={-30} textAnchor="end" height={60} />
                <YAxis yAxisId="left" tick={{ fontSize: 12 }} />
                <YAxis yAxisId="right" orientation="right" domain={[0, 1]} tick={{ fontSize: 12 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }}
                />
                <Legend />
                <Bar yAxisId="left" dataKey="avg_latency" name="Latency (s)" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="right" dataKey="avg_faithfulness" name="Faithfulness" fill="#22c55e" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="right" dataKey="avg_relevancy" name="Relevancy" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Success Rate - Horizontal Bar */}
          <div className="bg-card border rounded-lg p-6">
            <h2 className="text-lg font-semibold mb-4">Success Rate by Strategy</h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={strategyData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12 }} unit="%" />
                <YAxis type="category" dataKey="strategy" tick={{ fontSize: 12 }} width={80} />
                <Tooltip
                  contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }}
                  formatter={(value: number) => [`${value}%`, 'Success Rate']}
                />
                <Bar dataKey="success_rate" fill="#22c55e" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Test History Line Chart */}
      {historyData.length > 0 && (
        <div className="bg-card border rounded-lg p-6 mb-8">
          <h2 className="text-lg font-semibold mb-4">Tests Over Time (Last 30 Days)</h2>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={historyData}>
              <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
              <XAxis dataKey="date" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
              <Tooltip
                contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }}
              />
              <Line
                type="monotone"
                dataKey="count"
                name="Tests"
                stroke="hsl(var(--primary))"
                strokeWidth={2}
                dot={{ r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Recent Tests */}
      <div className="bg-card border rounded-lg p-6">
        <h2 className="text-xl font-semibold mb-4">Recent Tests</h2>
        {testsData?.items.length ? (
          <div className="space-y-3">
            {testsData.items.map((test) => (
              <div
                key={test.id}
                className="flex items-center justify-between p-3 bg-muted/50 rounded-md"
              >
                <div className="flex-1 truncate">
                  <p className="font-medium truncate">{test.query}</p>
                  <p className="text-sm text-muted-foreground">
                    {test.strategies.join(', ')}
                  </p>
                </div>
                <span className={`px-2 py-1 text-xs rounded-full ${
                  test.status === 'completed'
                    ? 'bg-green-100 text-green-800'
                    : test.status === 'failed'
                    ? 'bg-red-100 text-red-800'
                    : 'bg-yellow-100 text-yellow-800'
                }`}>
                  {test.status}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-muted-foreground text-center py-8">
            No tests yet. Go to the Test page to run your first query.
          </p>
        )}
      </div>
    </div>
  )
}
