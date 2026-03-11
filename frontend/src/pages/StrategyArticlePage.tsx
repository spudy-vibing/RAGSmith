import { useParams, Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { getStrategyById, getAdjacentStrategies, categoryLabels } from '@/content/strategies'
import { getStrategyContent } from '@/content/strategies/loader'
import { MarkdownRenderer } from '@/components/learn/MarkdownRenderer'
import { TableOfContents } from '@/components/learn/TableOfContents'
import { LearnSidebar } from '@/components/learn/LearnSidebar'
import { cn } from '@/lib/utils'

const difficultyColors = {
  beginner: 'bg-green-500/10 text-green-600 dark:text-green-400',
  intermediate: 'bg-blue-500/10 text-blue-600 dark:text-blue-400',
  advanced: 'bg-purple-500/10 text-purple-600 dark:text-purple-400',
}

export function StrategyArticlePage() {
  const { strategyId } = useParams<{ strategyId: string }>()
  const strategy = strategyId ? getStrategyById(strategyId) : undefined
  const content = strategyId ? getStrategyContent(strategyId) : undefined
  const { prev, next } = strategyId ? getAdjacentStrategies(strategyId) : {}

  if (!strategy) {
    return (
      <div className="p-6 text-center">
        <h1 className="text-2xl font-bold text-foreground mb-2">Strategy Not Found</h1>
        <p className="text-muted-foreground mb-4">
          The strategy "{strategyId}" doesn't exist.
        </p>
        <Link to="/learn" className="text-primary hover:underline">
          Back to Learn
        </Link>
      </div>
    )
  }

  return (
    <div className="p-6">
      {/* Mobile nav pills */}
      <div className="lg:hidden mb-4">
        <LearnSidebar />
      </div>

      <div className="flex gap-8 max-w-[1400px] mx-auto">
        {/* Left sidebar */}
        <div className="hidden lg:block w-52 shrink-0">
          <LearnSidebar />
        </div>

        {/* Main content */}
        <div className="flex-1 min-w-0 max-w-3xl">
          {/* Breadcrumb */}
          <div className="flex items-center gap-2 text-sm text-muted-foreground mb-4">
            <Link to="/learn" className="hover:text-foreground">
              Learn
            </Link>
            <span>/</span>
            <span className="text-foreground">{strategy.title}</span>
          </div>

          {/* Badges */}
          <div className="flex items-center gap-2 mb-4">
            <span className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
              {categoryLabels[strategy.category]}
            </span>
            <span
              className={cn(
                'text-xs px-2 py-0.5 rounded-full font-medium',
                difficultyColors[strategy.difficulty]
              )}
            >
              {strategy.difficulty}
            </span>
            {strategy.implemented ? (
              <span className="text-xs px-2 py-0.5 rounded-full bg-green-500/10 text-green-600 dark:text-green-400 font-medium">
                Implemented
              </span>
            ) : (
              <span className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
                Coming Soon
              </span>
            )}
          </div>

          {/* Article */}
          {content ? (
            <MarkdownRenderer content={content} />
          ) : (
            <div className="py-12 text-center text-muted-foreground">
              <p className="text-lg font-medium mb-2">Content coming soon</p>
              <p className="text-sm">
                This strategy hasn't been documented yet. Check back later!
              </p>
            </div>
          )}

          {/* Prev/Next navigation */}
          <div className="flex items-center justify-between mt-12 pt-6 border-t border-border">
            {prev ? (
              <Link
                to={`/learn/${prev.id}`}
                className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors"
              >
                <ChevronLeft className="h-4 w-4" />
                <div>
                  <p className="text-xs text-muted-foreground">Previous</p>
                  <p className="font-medium">{prev.title}</p>
                </div>
              </Link>
            ) : (
              <div />
            )}
            {next ? (
              <Link
                to={`/learn/${next.id}`}
                className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors text-right"
              >
                <div>
                  <p className="text-xs text-muted-foreground">Next</p>
                  <p className="font-medium">{next.title}</p>
                </div>
                <ChevronRight className="h-4 w-4" />
              </Link>
            ) : (
              <div />
            )}
          </div>
        </div>

        {/* Right TOC */}
        {content && (
          <div className="hidden xl:block w-56 shrink-0">
            <TableOfContents markdown={content} />
          </div>
        )}
      </div>
    </div>
  )
}
