const modules = import.meta.glob('./*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

export function getStrategyContent(id: string): string | undefined {
  const key = `./${id}.md`
  return modules[key]
}
