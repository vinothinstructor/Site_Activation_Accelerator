import { useEffect, useRef, useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Building2, ClipboardCheck, FileText, Calculator, ShieldCheck, Scale, type LucideIcon } from "lucide-react"
import { useActivationStore } from "@/store/activationStore"
import { useDelayedRunningToDone } from "@/hooks/useDelayedRunningToDone"
import { useTypewriterText } from "@/hooks/useTypewriterText"
import { easing, duration as durations } from "@/lib/motion"
import type { AgentName, AgentStatus } from "@/types/events"
import { InfoIcon } from "@/components/InfoIcon"

const AGENT_LABELS: Record<AgentName, string> = {
  site_selection: "Site Selection Agent",
  feasibility: "Feasibility Agent",
  contract: "Contract Agent",
  budget: "Budget Agent",
  regulatory: "Regulatory Agent",
  irb: "IRB Agent",
}

const AGENT_ICONS: Record<AgentName, LucideIcon> = {
  site_selection: Building2,
  feasibility: ClipboardCheck,
  contract: FileText,
  budget: Calculator,
  regulatory: ShieldCheck,
  irb: Scale,
}

function agentResultKey(agent: AgentName): keyof ReturnType<typeof useActivationStore.getState> {
  return ({
    site_selection: "siteSelection",
    feasibility: "feasibility",
    contract: "contract",
    budget: "budget",
    regulatory: "regulatory",
    irb: "irb",
  } as Record<AgentName, string>)[agent] as keyof ReturnType<typeof useActivationStore.getState>
}

export function AgentRow({ agent }: { agent: AgentName }) {
  const rawStatus = useActivationStore(s => s.agentStatuses[agent])
  const displayStatus = useDelayedRunningToDone(rawStatus, 2000)
  const { text: thought, isTyping } = useTypewriterText(agent)
  const result = useActivationStore(s => s[agentResultKey(agent)])
  const openAgentResult = useActivationStore(s => s.openAgentResult)

  const siteSelectionStatus = useActivationStore(s => s.agentStatuses.site_selection?.state)
  const allParallelDone = useActivationStore(s => {
    const names: AgentName[] = ["feasibility", "contract", "budget", "regulatory"]
    return names.every(name => s.agentStatuses[name]?.state === "done")
  })

  const depsCompleted =
    agent === "site_selection" ? true :
    agent === "irb" ? allParallelDone :
    siteSelectionStatus === "done"

  const status: AgentStatus = displayStatus ?? {
    state: "queued",
    progress: null,
    blocked_by_exception_id: null,
    started_at: null,
    completed_at: null,
  }

  const isActive = status.state === "running" || status.state === "blocked"
  const isClickable = status.state === "done" && result !== null
  const hasRecentlyCompleted = status.state === "done" && status.completed_at != null &&
    (Date.now() - new Date(status.completed_at).getTime()) < 8000
  const showThought = (isActive || hasRecentlyCompleted || isTyping) && thought.length > 0

  // Force re-render after 8-second thought window expires
  const [, setForceUpdate] = useState(0)
  useEffect(() => {
    if (status.state === "done" && status.completed_at) {
      const elapsed = Date.now() - new Date(status.completed_at).getTime()
      const remaining = Math.max(0, 8000 - elapsed)
      if (remaining > 0) {
        const t = setTimeout(() => setForceUpdate(n => n + 1), remaining)
        return () => clearTimeout(t)
      }
    }
  }, [status.state, status.completed_at])

  // 1-second teal emphasis when stream finishes
  const [streamJustCompleted, setStreamJustCompleted] = useState(false)
  const wasRunningRef = useRef(false)
  useEffect(() => {
    const wasRunning = wasRunningRef.current
    wasRunningRef.current = status.state === "running"
    if (wasRunning && status.state === "done" && thought.length > 0) {
      setStreamJustCompleted(true)
      const t = setTimeout(() => setStreamJustCompleted(false), 1000)
      return () => clearTimeout(t)
    }
  }, [status.state, thought])

  // 3-second emerald glow when agent transitions to done from any prior state
  const [recentlyCompleted, setRecentlyCompleted] = useState(false)
  const previousStateRef = useRef<string | null>(null)
  const completionTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  useEffect(() => {
    const previousState = previousStateRef.current
    const currentState = status.state
    previousStateRef.current = currentState

    const justBecameDone =
      currentState === "done" && previousState !== "done" && previousState !== null

    if (justBecameDone) {
      if (completionTimerRef.current) clearTimeout(completionTimerRef.current)
      setRecentlyCompleted(true)
      completionTimerRef.current = setTimeout(() => {
        setRecentlyCompleted(false)
        completionTimerRef.current = null
      }, 3000)
    }

    return () => {
      if (completionTimerRef.current) clearTimeout(completionTimerRef.current)
    }
  }, [status.state])

  const Icon = AGENT_ICONS[agent]

  return (
    <motion.div
      whileHover={isClickable ? { scale: 1.005 } : undefined}
      transition={{ duration: durations.micro }}
      onClick={() => isClickable && openAgentResult(agent)}
      tabIndex={isClickable ? 0 : undefined}
      role={isClickable ? "button" : undefined}
      className={`bg-white border-b last:border-b-0 transition-all duration-1000 px-4 border-l-4 ${
        recentlyCompleted
          ? "!border-l-emerald-500 !bg-emerald-50 shadow-[inset_0_0_0_1px] shadow-emerald-200"
          : "border-l-transparent"
      } ${isClickable ? "cursor-pointer hover:bg-gray-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-teal" : ""} ${
        status.state === "queued" ? "py-3" : "py-4"
      }`}
    >
      <div className="flex items-center gap-4">
        <div className="w-10 h-10 rounded-lg bg-navy/5 flex items-center justify-center flex-shrink-0">
          <Icon className="w-5 h-5 text-navy" strokeWidth={2} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 mb-2">
            <span className="font-semibold text-navy">{AGENT_LABELS[agent]}</span>
            <InfoIcon id={`agent-${agent.replace("_", "-")}`} />
            <StatusPill state={status.state} />
          </div>
          {status.state !== "queued" && <ProgressBar status={status} />}
          <ActivityText status={status} result={result} agent={agent} depsCompleted={depsCompleted} />
        </div>
      </div>

      {isClickable && (
        <div className="mt-2 ml-14 text-xs text-teal font-semibold">
          View details →
        </div>
      )}

      <AnimatePresence>
        {showThought && (
          <motion.div
            key="thought"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: durations.short, ease: easing.standard }}
            className={`mt-3 ml-12 px-3 py-2 border-l-2 border-teal text-sm italic leading-relaxed transition-all duration-500 ${
              streamJustCompleted
                ? "bg-teal/10 text-navy font-medium"
                : "bg-gray-50 text-gray-700"
            }`}
          >
            {thought}
            {isTyping && (
              <span className="inline-block w-1.5 h-3.5 ml-0.5 bg-teal align-middle animate-pulse" />
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}

function StatusPill({ state }: { state: AgentStatus["state"] }) {
  const colors: Record<AgentStatus["state"], string> = {
    queued: "bg-gray-200 text-gray-700",
    running: "bg-blue-100 text-blue-700",
    done: "bg-green-100 text-green-700",
    blocked: "bg-red-100 text-red-700",
  }
  return (
    <motion.span
      key={state}
      initial={{ scale: 0.85, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ duration: 0.35, ease: [0.34, 1.56, 0.64, 1] }}
      className={`px-2 py-0.5 text-xs font-semibold rounded uppercase ${colors[state]}`}
    >
      {state}
    </motion.span>
  )
}

function ProgressBar({ status }: { status: AgentStatus }) {
  const progress = status.progress

  if (progress === null && status.state === "running") {
    return (
      <div className="h-1.5 bg-gray-100 rounded overflow-hidden mb-1.5">
        <motion.div
          className="h-full bg-status-running"
          animate={{ x: ["-100%", "100%"] }}
          transition={{ duration: 1.6, repeat: Infinity, ease: easing.standard }}
          style={{ width: "30%" }}
        />
      </div>
    )
  }

  const targetWidth = status.state === "done" ? 100 : (progress ?? 0)
  const barColor =
    status.state === "done" ? "bg-status-done" :
    status.state === "blocked" ? "bg-status-blocked" :
    "bg-status-running"

  return (
    <div className="h-1.5 bg-gray-100 rounded overflow-hidden mb-1.5">
      <motion.div
        className={`h-full ${barColor}`}
        initial={{ width: "0%" }}
        animate={{ width: `${targetWidth}%` }}
        transition={{ duration: durations.medium, ease: easing.standard }}
      />
    </div>
  )
}

function ActivityText({ status, result, agent, depsCompleted }: {
  status: AgentStatus
  result: unknown
  agent: AgentName
  depsCompleted: boolean
}) {
  let text = ""
  if (status.state === "queued") {
    text = depsCompleted ? "Ready to start" : queuedWaitingText(agent)
  } else if (status.state === "blocked") {
    text = "Blocked — needs human review"
  } else if (status.state === "done" && result) {
    text = summarizeAgentResult(agent, result)
  } else if (status.state === "running") {
    text = "Working..."
  }
  return <div className="text-xs text-gray-500 mt-1.5">{text}</div>
}

function queuedWaitingText(agent: AgentName): string {
  switch (agent) {
    case "site_selection": return "Awaiting protocol input"
    case "feasibility": return "Awaiting site selection"
    case "contract": return "Awaiting site selection"
    case "budget": return "Awaiting site selection"
    case "regulatory": return "Awaiting site selection"
    case "irb": return "Awaiting protocol lock (4 agents)"
  }
}

function summarizeAgentResult(agent: AgentName, result: unknown): string {
  const r = result as Record<string, unknown>
  switch (agent) {
    case "site_selection":
      return `Ranked ${(r.ranked_sites as unknown[])?.length ?? 0} sites across ${
        Object.keys((r.country_distribution as object) ?? {}).length
      } countries`
    case "feasibility":
      return `Feasibility ${r.overall_feasibility ?? ""} · ${
        (r.risk_flags as unknown[])?.length ?? 0
      } risk flags`
    case "contract":
      if (r.outcome_summary) return r.outcome_summary as string
      return `${(r.redlines as unknown[])?.length ?? 0} CTAs redlined · ${
        (r.sites_with_exceptions as unknown[])?.length ?? 0
      } needed human review`
    case "budget":
      return `Total $${(((r.total_program_cost_usd as number) ?? 0) / 1_000_000).toFixed(2)}M · Saved $${
        (((r.savings_vs_baseline_usd as number) ?? 0) / 1_000_000).toFixed(2)
      }M vs baseline`
    case "regulatory":
      return `${r.countries_on_track ?? 0} of ${r.total_countries ?? 0} countries on track`
    case "irb":
      return `${r.countries_ready ?? 0} ready · ${r.countries_pending ?? 0} pending`
  }
}
