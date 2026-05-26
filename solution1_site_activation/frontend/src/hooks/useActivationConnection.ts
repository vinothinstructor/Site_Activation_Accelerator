import { useEffect, useRef } from "react"
import { useActivationStore } from "@/store/activationStore"
import { thoughtsStore } from "@/store/thoughtsStore"
import { handleWsEvent } from "@/store/wsHandler"
import { api, ActivationNotFoundError } from "@/lib/api"
import type { WSEvent } from "@/types/events"

const WS_BASE = "ws://localhost:8001"

export function useActivationConnection(activationId: string | null) {
  const setConnected = useActivationStore(s => s.setConnected)
  const setSnapshot = useActivationStore(s => s.setSnapshot)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!activationId) return

    let cancelled = false
    let heartbeatTimer: ReturnType<typeof setInterval> | null = null
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null
    let lastPingFromServer = Date.now()
    let pingWatchdog: ReturnType<typeof setInterval> | null = null

    async function connect() {
      if (cancelled) return
      try {
        const snapshot = await api.getState(activationId!)
        if (cancelled) return
        setSnapshot(snapshot)
        thoughtsStore.reset()

        const ws = new WebSocket(`${WS_BASE}/ws/activations/${activationId}`)
        wsRef.current = ws

        ws.onopen = () => {
          if (cancelled) return
          setConnected(true)
          lastPingFromServer = Date.now()

          heartbeatTimer = setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) {
              const localVersion = useActivationStore.getState().version
              ws.send(JSON.stringify({ type: "heartbeat", local_version: localVersion }))
            }
          }, 15000)

          pingWatchdog = setInterval(() => {
            if (Date.now() - lastPingFromServer > 30000) {
              ws.close()
            }
          }, 5000)
        }

        ws.onmessage = (e) => {
          if (cancelled) return
          let msg: WSEvent
          try {
            msg = JSON.parse(e.data) as WSEvent
          } catch {
            return
          }
          lastPingFromServer = Date.now()
          handleWsEvent(msg)
        }

        ws.onclose = () => {
          if (cancelled) return
          setConnected(false)
          if (heartbeatTimer) clearInterval(heartbeatTimer)
          if (pingWatchdog) clearInterval(pingWatchdog)
          heartbeatTimer = null
          pingWatchdog = null
          // connect() will call api.getState first; if the backend was restarted
          // and the activation is gone, ActivationNotFoundError will stop the loop.
          reconnectTimer = setTimeout(connect, 1500)
        }

        ws.onerror = (err) => {
          console.error("WebSocket error:", err)
        }
      } catch (err) {
        if (err instanceof ActivationNotFoundError) {
          // Activation no longer exists on this backend instance (backend restarted).
          // Stop retrying — the user will need to start a new activation.
          console.warn("Activation not found — stopping reconnect loop.", err.message)
          setConnected(false)
          return
        }
        console.error("Failed to connect:", err)
        if (!cancelled) {
          reconnectTimer = setTimeout(connect, 1500)
        }
      }
    }

    connect()

    return () => {
      cancelled = true
      wsRef.current?.close()
      if (heartbeatTimer) clearInterval(heartbeatTimer)
      if (pingWatchdog) clearInterval(pingWatchdog)
      if (reconnectTimer) clearTimeout(reconnectTimer)
      setConnected(false)
    }
  }, [activationId, setConnected, setSnapshot])
}
