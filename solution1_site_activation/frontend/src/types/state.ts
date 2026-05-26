import type { AgentStatus, KPIs, ExceptionRecord, AgentName } from "./events"

export interface ActivationStateSnapshot {
  activation_id: string
  request: {
    protocol_synopsis: string
    target_countries: string[]
  }
  version: number
  site_selection: unknown | null
  feasibility: unknown | null
  contract: unknown | null
  budget: unknown | null
  regulatory: unknown | null
  irb: unknown | null
  agent_statuses: Record<AgentName, AgentStatus>
  exceptions: ExceptionRecord[]
  kpis: KPIs
}
