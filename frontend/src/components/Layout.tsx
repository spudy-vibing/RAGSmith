import { Outlet, NavLink } from 'react-router-dom'
import { LayoutDashboard, FlaskConical, GitCompare, Layers, Database, BookOpen } from 'lucide-react'
import { cn } from '@/lib/utils'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/test', icon: FlaskConical, label: 'Test' },
  { to: '/compare', icon: GitCompare, label: 'Compare' },
  { to: '/batch', icon: Layers, label: 'Batch' },
  { to: '/data', icon: Database, label: 'Data' },
  { to: '/learn', icon: BookOpen, label: 'Learn' },
]

export function Layout() {
  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar */}
      <aside className="w-64 border-r bg-card">
        <div className="p-6">
          <h1 className="text-2xl font-bold text-primary">RAGSmith</h1>
          <p className="text-sm text-muted-foreground">RAG Strategy Testing</p>
        </div>
        <nav className="px-3">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
                )
              }
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
