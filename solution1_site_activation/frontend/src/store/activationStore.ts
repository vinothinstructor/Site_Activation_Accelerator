import { create } from "zustand"
import type { AgentName, AgentStatus, KPIs, ExceptionRecord, WSEvent } from "@/types/events"
import type { ActivationStateSnapshot } from "@/types/state"

interface ActivationStore {
  activationId: string | null
  version: number
  isConnected: boolean
  request: { protocol_synopsis: string; target_countries: string[] } | null
  agentStatuses: Record<AgentName, AgentStatus | null>
  exceptions: ExceptionRecord[]
  kpis: KPIs | null
  siteSelection: unknown | null
  feasibility: unknown | null
  contract: unknown | null
  budget: unknown | null
  regulatory: unknown | null
  irb: unknown | null
  openedExceptionId: string | null
  resolvingExceptionId: string | null
  openedAgentResult: AgentName | null
  spotlightEndsAt: number | null

  setActivationId: (id: string) => void
  setSnapshot: (snapshot: ActivationStateSnapshot) => void
  setConnected: (connected: boolean) => void
  applyEvent: (event: WSEvent) => void
  openException: (id: string) => void
  closeException: () => void
  setResolving: (id: string | null) => void
  openAgentResult: (agent: AgentName) => void
  closeAgentResult: () => void
  triggerSpotlight: () => void
  reset: () => void
}

const EMPTY_AGENT_STATUSES: Record<AgentName, AgentStatus | null> = {
  site_selection: null,
  feasibility: null,
  contract: null,
  budget: null,
  regulatory: null,
  irb: null,
}

const INITIAL_STATE = {
  activationId: null,
  version: 0,
  isConnected: false,
  request: null,
  agentStatuses: { ...EMPTY_AGENT_STATUSES },
  exceptions: [] as ExceptionRecord[],
  kpis: null,
  siteSelection: null,
  feasibility: null,
  contract: null,
  budget: null,
  regulatory: null,
  irb: null,
  openedExceptionId: null,
  resolvingExceptionId: null,
  openedAgentResult: null,
  spotlightEndsAt: null,
}

export const useActivationStore = create<ActivationStore>((set, get) => ({
  ...INITIAL_STATE,

  setActivationId: (id) => set({ activationId: id }),

  setSnapshot: (snapshot) => set({
    activationId: snapshot.activation_id,
    version: snapshot.version,
    request: snapshot.request,
    agentStatuses: { ...EMPTY_AGENT_STATUSES, ...snapshot.agent_statuses },
    exceptions: snapshot.exceptions,
    kpis: snapshot.kpis,
    siteSelection: snapshot.site_selection,
    feasibility: snapshot.feasibility,
    contract: snapshot.contract,
    budget: snapshot.budget,
    regulatory: snapshot.regulatory,
    irb: snapshot.irb,
  }),

  setConnected: (connected) => set({ isConnected: connected }),

  applyEvent: (event) => {
    const state = get()
    switch (event.type) {
      case "agent_status_changed":
        set({
          version: event.version,
          agentStatuses: { ...state.agentStatuses, [event.agent]: event.status },
        })
        return

      case "agent_completed":
        set({
          version: event.version,
          agentStatuses: { ...state.agentStatuses, [event.agent]: event.status },
          [agentResultKey(event.agent)]: event.result,
        } as Partial<ActivationStore>)
        return

      case "exception_raised":
        set({
          version: event.version,
          exceptions: [...state.exceptions, event.exception],
          spotlightEndsAt: Date.now() + 2200,
        })
        return

      case "exception_resolved": {
        const exceptions = state.exceptions.map(e =>
          e.exception_id === event.exception.exception_id ? event.exception : e
        )
        let openedExceptionId = state.openedExceptionId
        if (openedExceptionId === event.exception.exception_id) openedExceptionId = null
        let resolvingExceptionId = state.resolvingExceptionId
        if (resolvingExceptionId === event.exception.exception_id) resolvingExceptionId = null
        set({ version: event.version, exceptions, openedExceptionId, resolvingExceptionId })
        return
      }

      case "kpis_updated":
        set({ version: event.version, kpis: event.kpis })
        return

      case "activation_completed":
        set({ version: event.version })
        return

      default:
        return
    }
  },

  openException: (id) => set({ openedExceptionId: id }),
  closeException: () => set({ openedExceptionId: null }),
  setResolving: (id) => set({ resolvingExceptionId: id }),
  openAgentResult: (agent) => set({ openedAgentResult: agent }),
  closeAgentResult: () => set({ openedAgentResult: null }),
  triggerSpotlight: () => set({ spotlightEndsAt: Date.now() + 2200 }),

  reset: () => set({ ...INITIAL_STATE, agentStatuses: { ...EMPTY_AGENT_STATUSES } }),
}))

function agentResultKey(agent: AgentName): string {
  return ({
    site_selection: "siteSelection",
    feasibility: "feasibility",
    contract: "contract",
    budget: "budget",
    regulatory: "regulatory",
    irb: "irb",
  } as Record<AgentName, string>)[agent]
}
