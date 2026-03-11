import { Link } from 'react-router-dom'
import type { StrategyMeta } from '@/content/strategies'
import { cn } from '@/lib/utils'

interface StrategyCardProps {
  strategy: StrategyMeta
}

const difficultyColors = {
  beginner: 'bg-green-500/10 text-green-600 dark:text-green-400',
  intermediate: 'bg-blue-500/10 text-blue-600 dark:text-blue-400',
  advanced: 'bg-purple-500/10 text-purple-600 dark:text-purple-400',
}

export function StrategyCard({ strategy }: StrategyCardProps) {
  return (
    <Link
      to={`/learn/${strategy.id}`}
      className="block rounded-lg border bg-card p-4 hover:border-primary/50 hover:shadow-sm transition-all"
    >
      <div className="flex items-start justify-between gap-2 mb-2">
        <h3 className="font-semibold text-foreground">{strategy.title}</h3>
        {!strategy.implemented && (
          <span className="shrink-0 text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
            Coming Soon
          </span>
        )}
      </div>
      <p className="text-sm text-muted-foreground leading-relaxed mb-3">{strategy.description}</p>
      <div className="flex items-center gap-2">
        <span
          className={cn(
            'text-xs px-2 py-0.5 rounded-full font-medium',
            difficultyColors[strategy.difficulty]
          )}
        >
          {strategy.difficulty}
        </span>
        {strategy.implemented && (
          <span className="text-xs px-2 py-0.5 rounded-full bg-green-500/10 text-green-600 dark:text-green-400 font-medium">
            Implemented
          </span>
        )}
      </div>
    </Link>
  )
}
