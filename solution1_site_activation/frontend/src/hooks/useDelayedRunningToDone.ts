import { useEffect, useState, useRef } from "react"
import type { AgentStatus } from "@/types/events"

export function useDelayedRunningToDone(
  status: AgentStatus | null,
  minMs = 2000,
): AgentStatus | null {
  const [displayed, setDisplayed] = useState<AgentStatus | null>(status)
  const startedRunningAt = useRef<number | null>(null)

  useEffect(() => {
    if (!status) {
      setDisplayed(null)
      return
    }
    if (status.state === "running" && startedRunningAt.current === null) {
      startedRunningAt.current = Date.now()
    }
    if (status.state === "done" && startedRunningAt.current !== null) {
      const elapsed = Date.now() - startedRunningAt.current
      const remaining = Math.max(0, minMs - elapsed)
      const t = setTimeout(() => setDisplayed(status), remaining)
      return () => clearTimeout(t)
    }
    setDisplayed(status)
  }, [status, minMs])

  return displayed
}
