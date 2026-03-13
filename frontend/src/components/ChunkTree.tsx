import { useState } from 'react'
import { ChevronDown, ChevronRight, FileText, GitBranch } from 'lucide-react'
import type { RetrievedChunk } from '@/lib/api'
import { cn } from '@/lib/utils'

interface ChunkTreeProps {
  chunks: RetrievedChunk[]
}

interface ParentNode {
  chunk: RetrievedChunk
  children: RetrievedChunk[]
}

/**
 * Visualizes parent-child chunk relationships from the parent_document strategy.
 * Parent chunks have metadata.role === "parent" and metadata.matched_children.
 */
export function ChunkTree({ chunks }: ChunkTreeProps) {
  // Group chunks: parents with their matched children
  const parentNodes: ParentNode[] = chunks
    .filter(c => c.metadata?.role === 'parent')
    .map(parent => ({
      chunk: parent,
      children: (parent.metadata?.matched_children as string[] || [])
        .map(childId => chunks.find(c => c.chunk_id === childId))
        .filter((c): c is RetrievedChunk => c !== undefined),
    }))

  if (parentNodes.length === 0) return null

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground mb-1">
        <GitBranch className="h-3.5 w-3.5" />
        Parent-Child Chunk Hierarchy
      </div>
      {parentNodes.map((node, idx) => (
        <ParentNodeItem key={node.chunk.chunk_id} node={node} index={idx} />
      ))}
    </div>
  )
}

function ParentNodeItem({ node, index }: { node: ParentNode; index: number }) {
  const [expanded, setExpanded] = useState(index === 0)
  const childScore = node.chunk.metadata?.child_score as number | undefined

  return (
    <div className="border rounded-md overflow-hidden">
      {/* Parent header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-3 py-2 flex items-start gap-2 text-left hover:bg-muted/30 transition-colors"
      >
        {expanded ? (
          <ChevronDown className="h-4 w-4 mt-0.5 shrink-0 text-muted-foreground" />
        ) : (
          <ChevronRight className="h-4 w-4 mt-0.5 shrink-0 text-muted-foreground" />
        )}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-medium bg-blue-100 text-blue-800 px-1.5 py-0.5 rounded">
              Parent {index + 1}
            </span>
            <span className="text-xs text-muted-foreground font-mono">
              Score: {node.chunk.score.toFixed(3)}
            </span>
            {childScore !== undefined && (
              <span className="text-xs text-muted-foreground">
                (best child: {childScore.toFixed(3)})
              </span>
            )}
            {node.children.length > 0 && (
              <span className="text-xs text-muted-foreground">
                {node.children.length} matched {node.children.length === 1 ? 'child' : 'children'}
              </span>
            )}
          </div>
          <p className="text-xs text-muted-foreground line-clamp-2">{node.chunk.text}</p>
        </div>
      </button>

      {/* Children */}
      {expanded && node.children.length > 0 && (
        <div className="border-t bg-muted/10">
          {node.children.map((child, childIdx) => (
            <div
              key={child.chunk_id}
              className="flex items-start gap-2 px-3 py-2 ml-6 border-l-2 border-blue-200"
            >
              <FileText className="h-3.5 w-3.5 mt-0.5 shrink-0 text-blue-400" />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-medium bg-blue-50 text-blue-600 px-1.5 py-0.5 rounded">
                    Child {childIdx + 1}
                  </span>
                  <span className="text-xs text-muted-foreground font-mono">
                    Score: {child.score.toFixed(3)}
                  </span>
                </div>
                <p className="text-xs text-muted-foreground line-clamp-2">{child.text}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Expanded parent text */}
      {expanded && (
        <div className="border-t px-3 py-2 bg-muted/5">
          <p className="text-xs font-medium text-muted-foreground mb-1">Full parent context:</p>
          <p className="text-sm whitespace-pre-wrap line-clamp-6">{node.chunk.text}</p>
          {node.chunk.section && (
            <p className="text-xs text-muted-foreground mt-1">Section: {node.chunk.section}</p>
          )}
        </div>
      )}
    </div>
  )
}
