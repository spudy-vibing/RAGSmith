const SUGGESTED_QUERIES = [
  "What were Apple's total net sales for fiscal year 2023?",
  "What are the key risk factors mentioned by NVIDIA?",
  "How did Microsoft's cloud revenue change year over year?",
  "What is Amazon's long-term debt position?",
  "Describe Tesla's business strategy from their latest 10-K",
  "What were Alphabet's R&D expenses?",
  "How does Johnson & Johnson describe their competitive landscape?",
  "What restructuring charges did Meta report?",
]

interface QueryInputProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
}

export function QueryInput({ value, onChange, placeholder }: QueryInputProps) {
  return (
    <div className="space-y-2">
      <label className="text-sm font-medium">Query</label>
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        rows={4}
        className="w-full px-4 py-3 bg-background border rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-primary/50 font-mono text-sm"
      />
      <p className="text-xs text-muted-foreground text-right">
        {value.length} / 2000 characters
      </p>

      {!value && (
        <div className="space-y-1.5">
          <p className="text-xs font-medium text-muted-foreground">Try a question:</p>
          <div className="flex flex-wrap gap-1.5">
            {SUGGESTED_QUERIES.map((q) => (
              <button
                key={q}
                onClick={() => onChange(q)}
                className="px-2.5 py-1 text-xs bg-muted hover:bg-muted/80 rounded-md text-muted-foreground hover:text-foreground transition-colors text-left"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
