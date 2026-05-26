import { useActivationStore } from "./activationStore"
import { thoughtsStore } from "./thoughtsStore"
import { api } from "@/lib/api"
import type { WSEvent } from "@/types/events"

export function handleWsEvent(event: WSEvent): void {
  const store = useActivationStore.getState()

  // Gap check for versioned state events
  if ("version" in event) {
    if (event.version > store.version + 1) {
      if (store.activationId) {
        api.getState(store.activationId).then(snapshot => {
          const localStore = useActivationStore.getState()
          const prevOpenedId = localStore.openedExceptionId
          const prevResolvingId = localStore.resolvingExceptionId

          localStore.setSnapshot(snapshot)

          // If exception_resolved was dropped by this gap-check, reconcile UI state
          if (prevOpenedId) {
            const exc = snapshot.exceptions.find(e => e.exception_id === prevOpenedId)
            if (exc && exc.status !== "pending") {
              useActivationStore.setState({ openedExceptionId: null })
            }
          }
          if (prevResolvingId) {
            const exc = snapshot.exceptions.find(e => e.exception_id === prevResolvingId)
            if (exc && exc.status !== "pending") {
              useActivationStore.setState({ resolvingExceptionId: null })
            }
          }
        }).catch(console.error)
      }
      return
    }
  }

  if (event.type === "agent_thought_chunk") {
    thoughtsStore.append(event.agent, event.chunk)
    return
  }

  if (event.type === "state_snapshot_recommended") {
    if (store.activationId) {
      api.getState(store.activationId).then(snapshot => {
        useActivationStore.getState().setSnapshot(snapshot)
      }).catch(console.error)
    }
    return
  }

  if (event.type === "ping") return

  store.applyEvent(event)

  // Snapshot the final thought log when an agent completes so result drawers can show it
  if (event.type === "agent_completed") {
    thoughtsStore.finalize(event.agent)
  }
}
