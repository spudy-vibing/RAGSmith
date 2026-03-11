import { strategies, categoryOrder, categoryLabels, type StrategyCategory } from '@/content/strategies'
import { StrategyCard } from '@/components/learn/StrategyCard'

export function LearnPage() {
  const grouped = categoryOrder.reduce(
    (acc, cat) => {
      acc[cat] = strategies.filter((s) => s.category === cat)
      return acc
    },
    {} as Record<StrategyCategory, typeof strategies>
  )

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-foreground">Learn RAG Strategies</h1>
        <p className="text-muted-foreground mt-2">
          Deep-dive into each retrieval-augmented generation strategy — how it works, when to use
          it, and how RAGSmith implements it.
        </p>
      </div>

      <div className="space-y-10">
        {categoryOrder.map((cat) => (
          <section key={cat}>
            <h2 className="text-lg font-semibold text-foreground mb-4">
              {categoryLabels[cat]}
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {grouped[cat].map((s) => (
                <StrategyCard key={s.id} strategy={s} />
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
