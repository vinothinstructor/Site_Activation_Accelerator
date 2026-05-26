export type AgentName =
  | "site_selection" | "feasibility" | "contract"
  | "budget" | "regulatory" | "irb"

export interface AgentStatus {
  state: "queued" | "running" | "blocked" | "done"
  progress: number | null
  blocked_by_exception_id: string | null
  started_at: string | null
  completed_at: string | null
}

export interface KPIs {
  days_saved: number
  cost_saved_usd: number
  completion_pct: number
  exceptions_count: number
  last_recomputed_at: string
}

export interface CTADeviation {
  clause_id: string
  clause_title: string
  original_text: string
  proposed_text: string
  reason: string
  severity: "minor" | "moderate" | "major"
}

export interface CTADiffPayload {
  master_cta_text: string
  proposed_redline_text: string
  deviations: CTADeviation[]
  affected_site_ids: string[]
}

export interface ExceptionResolution {
  action: "approve" | "modify" | "reject"
  payload: Record<string, unknown>
  resolved_at: string
  resolved_by: string
}

export interface ExceptionRecord {
  exception_id: string
  activation_id: string
  severity: "info" | "warn" | "blocked"
  agent_name: string
  title: string
  description: string
  site_id: string | null
  raised_at: string
  requires_human_input: boolean
  resolution_options: ("approve" | "modify" | "reject")[]
  suggested_action: string
  payload: CTADiffPayload
  status: "pending" | "resolved" | "rejected"
  resolution: ExceptionResolution | null
}

export type StateEvent =
  | { type: "agent_status_changed"; version: number; agent: AgentName; status: AgentStatus }
  | { type: "agent_completed"; version: number; agent: AgentName; status: AgentStatus; result: unknown }
  | { type: "exception_raised"; version: number; exception: ExceptionRecord }
  | { type: "exception_resolved"; version: number; exception: ExceptionRecord }
  | { type: "kpis_updated"; version: number; kpis: KPIs }
  | { type: "activation_completed"; version: number; final_state_summary: {
      total_duration_ms: number
      total_exceptions: number
    } }

export type AmbientEvent =
  | { type: "agent_thought_chunk"; agent: AgentName; chunk: string }
  | { type: "state_snapshot_recommended" }
  | { type: "ping"; server_time: string }

export type WSEvent = StateEvent | AmbientEvent
