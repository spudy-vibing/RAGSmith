import { Link } from 'react-router-dom'
import { Info, BookOpen } from 'lucide-react'
import type { Strategy } from '@/lib/api'
import { cn } from '@/lib/utils'

interface StrategySelectorProps {
  strategies: Strategy[]
  selected: string[]
  onToggle: (name: string) => void
}

export function StrategySelector({ strategies, selected, onToggle }: StrategySelectorProps) {
  const categories = ['basic', 'retrieval', 'hierarchical', 'self-corrective', 'agentic']

  const groupedStrategies = categories.reduce((acc, category) => {
    acc[category] = strategies.filter((s) => s.category === category)
    return acc
  }, {} as Record<string, Strategy[]>)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium">Strategies</label>
        <span className="text-xs text-muted-foreground">
          {selected.length} selected
        </span>
      </div>

      <div className="space-y-3">
        {categories.map((category) => {
          const categoryStrategies = groupedStrategies[category]
          if (!categoryStrategies?.length) return null

          return (
            <div key={category} className="space-y-2">
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                {category}
              </p>
              <div className="grid grid-cols-2 gap-2">
                {categoryStrategies.map((strategy) => (
                  <button
                    key={strategy.name}
                    onClick={() => onToggle(strategy.name)}
                    className={cn(
                      'flex items-center justify-between px-3 py-2 text-sm rounded-md border transition-colors',
                      selected.includes(strategy.name)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-card hover:bg-accent border-border'
                    )}
                  >
                    <span className="truncate">{strategy.display_name}</span>
                    <span className="flex items-center gap-1 shrink-0">
                      {strategy.requires_neo4j && (
                        <Info className="h-3 w-3" />
                      )}
                      <Link
                        to={`/learn/${strategy.name}`}
                        onClick={(e) => e.stopPropagation()}
                        className="opacity-50 hover:opacity-100 transition-opacity"
                        title={`Learn about ${strategy.display_name}`}
                      >
                        <BookOpen className="h-3 w-3" />
                      </Link>
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )
        })}
      </div>

      {strategies.length === 0 && (
        <div className="text-center py-4 text-muted-foreground text-sm">
          Loading strategies...
        </div>
      )}
    </div>
  )
}
