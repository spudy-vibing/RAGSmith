import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import {
  strategies,
  categoryOrder,
  categoryLabels,
  type StrategyCategory,
} from '@/content/strategies'

export function LearnSidebar() {
  const grouped = categoryOrder.reduce(
    (acc, cat) => {
      acc[cat] = strategies.filter((s) => s.category === cat)
      return acc
    },
    {} as Record<StrategyCategory, typeof strategies>
  )

  return (
    <>
      {/* Desktop sidebar */}
      <nav className="hidden lg:block sticky top-8 space-y-4">
        <NavLink
          to="/learn"
          end
          className={({ isActive }) =>
            cn(
              'block text-sm font-medium px-3 py-1.5 rounded-md transition-colors',
              isActive
                ? 'bg-primary text-primary-foreground'
                : 'text-muted-foreground hover:text-foreground hover:bg-accent'
            )
          }
        >
          All Strategies
        </NavLink>

        {categoryOrder.map((cat) => (
          <div key={cat}>
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider px-3 mb-1.5">
              {categoryLabels[cat]}
            </p>
            {grouped[cat].map((s) => (
              <NavLink
                key={s.id}
                to={`/learn/${s.id}`}
                className={({ isActive }) =>
                  cn(
                    'block text-sm px-3 py-1.5 rounded-md transition-colors',
                    isActive
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent',
                    !s.implemented && 'opacity-50'
                  )
                }
              >
                {s.title}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>

      {/* Mobile horizontal pills */}
      <nav className="lg:hidden flex gap-2 overflow-x-auto pb-2 -mx-2 px-2 scrollbar-none">
        <NavLink
          to="/learn"
          end
          className={({ isActive }) =>
            cn(
              'shrink-0 text-sm px-3 py-1.5 rounded-full border transition-colors',
              isActive
                ? 'bg-primary text-primary-foreground border-primary'
                : 'text-muted-foreground border-border hover:bg-accent'
            )
          }
        >
          All
        </NavLink>
        {strategies.map((s) => (
          <NavLink
            key={s.id}
            to={`/learn/${s.id}`}
            className={({ isActive }) =>
              cn(
                'shrink-0 text-sm px-3 py-1.5 rounded-full border transition-colors',
                isActive
                  ? 'bg-primary text-primary-foreground border-primary'
                  : 'text-muted-foreground border-border hover:bg-accent',
                !s.implemented && 'opacity-50'
              )
            }
          >
            {s.title}
          </NavLink>
        ))}
      </nav>
    </>
  )
}
