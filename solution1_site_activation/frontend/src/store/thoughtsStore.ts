import { useSyncExternalStore } from "react"
import type { AgentName } from "@/types/events"

class ThoughtsStore {
  private buffers: Partial<Record<AgentName, string>> = {}
  private finalLogs: Partial<Record<AgentName, string>> = {}
  private listeners: Map<AgentName, Set<() => void>> = new Map()

  append(agent: AgentName, chunk: string): void {
    this.buffers[agent] = (this.buffers[agent] ?? "") + chunk
    const listeners = this.listeners.get(agent)
    if (listeners) {
      listeners.forEach(fn => fn())
    }
  }

  /** Snapshots the current buffer into finalLogs so the result drawer can replay it. */
  finalize(agent: AgentName): void {
    if (this.buffers[agent]) {
      this.finalLogs[agent] = this.buffers[agent]
    }
  }

  clear(agent: AgentName): void {
    this.buffers[agent] = ""
    const listeners = this.listeners.get(agent)
    if (listeners) {
      listeners.forEach(fn => fn())
    }
  }

  subscribe(agent: AgentName, fn: () => void): () => void {
    if (!this.listeners.has(agent)) {
      this.listeners.set(agent, new Set())
    }
    this.listeners.get(agent)!.add(fn)
    return () => {
      this.listeners.get(agent)?.delete(fn)
    }
  }

  get(agent: AgentName): string {
    return this.buffers[agent] ?? ""
  }

  getFinalLog(agent: AgentName): string {
    return this.finalLogs[agent] ?? ""
  }

  reset(): void {
    this.buffers = {}
    this.finalLogs = {}
    for (const set of this.listeners.values()) {
      set.forEach(fn => fn())
    }
  }
}

export const thoughtsStore = new ThoughtsStore()

export function useAgentThought(agent: AgentName): string {
  return useSyncExternalStore(
    cb => thoughtsStore.subscribe(agent, cb),
    () => thoughtsStore.get(agent),
  )
}
