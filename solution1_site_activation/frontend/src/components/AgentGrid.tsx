import { AgentRow } from "./AgentRow"
import { useSpotlightActive } from "@/hooks/useSpotlight"
import type { AgentName } from "@/types/events"

const AGENT_ORDER: AgentName[] = [
  "site_selection", "feasibility", "contract",
  "budget", "regulatory", "irb",
]

export function AgentGrid() {
  const spotlightActive = useSpotlightActive()

  return (
    <div className={`bg-white rounded-lg shadow-sm border overflow-hidden transition-opacity duration-700 ${
      spotlightActive ? "opacity-60" : "opacity-100"
    }`}>
      <div className="px-4 py-3 border-b bg-gray-50 flex items-center gap-2">
        <div className="w-2 h-2 rounded-full bg-teal animate-pulse" />
        <span className="text-xs font-semibold uppercase tracking-wider text-gray-600">
          Agent Activity · Live
        </span>
      </div>
      {AGENT_ORDER.map(agent => (
        <AgentRow key={agent} agent={agent} />
      ))}
    </div>
  )
}
