import { Brain } from "lucide-react"
import { thoughtsStore } from "@/store/thoughtsStore"
import type { AgentName } from "@/types/events"

export function ThoughtLogSection({ agent }: { agent: AgentName }) {
  const log = thoughtsStore.getFinalLog(agent)

  if (!log) {
    return (
      <section className="mt-6 pt-6 border-t border-gray-100">
        <div className="flex items-center gap-2 text-xs uppercase tracking-wide text-gray-400 mb-2">
          <Brain className="w-3.5 h-3.5" />
          Agent Reasoning Log
        </div>
        <div className="text-sm text-gray-400 italic">
          No reasoning log captured for this agent.
        </div>
      </section>
    )
  }

  return (
    <section className="mt-6 pt-6 border-t border-gray-100">
      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
        <Brain className="w-3.5 h-3.5" />
        Agent Reasoning Log
      </div>
      <div className="bg-gray-50 border-l-4 border-teal p-4 rounded-r">
        <p className="text-sm text-gray-700 italic leading-relaxed whitespace-pre-wrap">
          {log}
        </p>
      </div>
    </section>
  )
}
