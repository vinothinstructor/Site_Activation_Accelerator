import type { ActivationStateSnapshot } from "@/types/state"

const BASE = "http://localhost:8001"

export class ActivationNotFoundError extends Error {
  constructor(activationId: string) {
    super(`Activation ${activationId} not found (404)`)
    this.name = "ActivationNotFoundError"
  }
}

export const api = {
  async startActivation(req: {
    protocol_synopsis: string
    target_countries: string[]
  }): Promise<{ activation_id: string; ws_url: string }> {
    const r = await fetch(`${BASE}/activations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    })
    if (!r.ok) throw new Error(`POST /activations failed: ${r.status}`)
    return r.json()
  },

  async getState(activationId: string): Promise<ActivationStateSnapshot> {
    const r = await fetch(`${BASE}/activations/${activationId}/state`)
    if (r.status === 404) throw new ActivationNotFoundError(activationId)
    if (!r.ok) throw new Error(`GET /activations/${activationId}/state failed: ${r.status}`)
    const wrapper = await r.json()
    // Backend returns { state, version, status }; merge version into state
    return { ...wrapper.state, version: wrapper.version }
  },

  async getDemoProtocol(): Promise<string> {
    const r = await fetch(`${BASE}/activations/demo-protocol`)
    if (!r.ok) throw new Error(`GET demo-protocol failed: ${r.status}`)
    const { text } = await r.json()
    return text
  },

  async resolveException(
    activationId: string,
    exceptionId: string,
    body: { action: "approve" | "modify" | "reject"; payload?: unknown }
  ): Promise<{ status: string; exception_id: string; resolution?: unknown }> {
    const r = await fetch(
      `${BASE}/activations/${activationId}/exceptions/${exceptionId}/resolve`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...body, payload: body.payload ?? {} }),
      }
    )
    if (!r.ok) throw new Error(`POST resolve failed: ${r.status}`)
    return r.json()
  },

  async checkHealth(): Promise<{ status: string; llm_mode: string }> {
    const r = await fetch(`${BASE}/health`)
    return r.json()
  },
}
