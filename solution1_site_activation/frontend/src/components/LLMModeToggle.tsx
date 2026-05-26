import { useEffect, useState } from "react"
import { Cpu, Database, Zap, TestTube } from "lucide-react"

type LLMMode = "mock" | "fake" | "cached" | "live"

const MODE_CONFIG: Record<LLMMode, { label: string; sublabel: string; icon: typeof Cpu; color: string }> = {
  mock: {
    label: "Mock",
    sublabel: "Templated, no LLM",
    icon: Cpu,
    color: "text-gray-300",
  },
  fake: {
    label: "Fake",
    sublabel: "Simulated LLM (deterministic)",
    icon: TestTube,
    color: "text-purple-400",
  },
  cached: {
    label: "Cached",
    sublabel: "Real LLM (replayed)",
    icon: Database,
    color: "text-teal",
  },
  live: {
    label: "Live",
    sublabel: "Real LLM (real-time)",
    icon: Zap,
    color: "text-amber-400",
  },
}

export function LLMModeToggle() {
  const [mode, setMode] = useState<LLMMode>("mock")
  const [loading, setLoading] = useState(false)
  const [showMenu, setShowMenu] = useState(false)

  useEffect(() => {
    fetch("/api/system/llm-mode")
      .then(r => r.json())
      .then(d => setMode(d.mode as LLMMode))
      .catch(() => {})
  }, [])

  const switchMode = async (next: LLMMode) => {
    if (next === mode || loading) return
    setLoading(true)
    setShowMenu(false)
    try {
      const r = await fetch("/api/system/llm-mode", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: next }),
      })
      const d = await r.json()
      setMode(d.mode as LLMMode)
    } catch {
      // keep current mode on error
    } finally {
      setLoading(false)
    }
  }

  const current = MODE_CONFIG[mode]
  const Icon = current.icon

  return (
    <div className="relative">
      <button
        onClick={() => setShowMenu(v => !v)}
        disabled={loading}
        title={current.sublabel}
        className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-semibold border border-white/20 hover:bg-white/10 transition-colors disabled:opacity-50"
      >
        <Icon className={`w-3.5 h-3.5 ${current.color}`} />
        <span className={`${current.color}`}>{current.label}</span>
      </button>

      {showMenu && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setShowMenu(false)} />
          <div className="absolute right-0 top-full mt-1.5 z-50 bg-white text-navy rounded shadow-lg border border-gray-200 min-w-[200px] py-1">
            {(Object.entries(MODE_CONFIG) as [LLMMode, typeof MODE_CONFIG[LLMMode]][]).map(([key, cfg]) => {
              const ModeIcon = cfg.icon
              return (
                <button
                  key={key}
                  onClick={() => switchMode(key)}
                  className={`w-full flex items-center gap-2.5 px-3 py-2.5 text-xs hover:bg-gray-50 transition-colors ${
                    key === mode ? "font-semibold" : "text-gray-700"
                  }`}
                >
                  <ModeIcon className={`w-3.5 h-3.5 flex-shrink-0 ${
                    key === mode ? cfg.color.replace("text-gray-300", "text-gray-500") : "text-gray-400"
                  }`} />
                  <div className="flex-1 text-left">
                    <div className={key === mode ? cfg.color.replace("text-gray-300", "text-navy") : ""}>{cfg.label}</div>
                    <div className="text-[10px] text-gray-400 font-normal">{cfg.sublabel}</div>
                  </div>
                  {key === mode && <span className="text-teal ml-auto">✓</span>}
                </button>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}
