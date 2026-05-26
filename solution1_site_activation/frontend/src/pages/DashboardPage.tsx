import { useEffect } from "react"
import { useParams } from "react-router-dom"
import { LayoutGroup } from "framer-motion"
import { AppChrome } from "@/components/AppChrome"
import { KPIStrip } from "@/components/KPIStrip"
import { AgentGrid } from "@/components/AgentGrid"
import { ExceptionQueue } from "@/components/ExceptionQueue"
import { ExceptionDrawer } from "@/components/ExceptionDrawer"
import { CompletionSummary } from "@/components/CompletionSummary"
import { PostCompletionPanels } from "@/components/PostCompletionPanels"
import { ResultDrawerRouter } from "@/components/result-drawers/ResultDrawerRouter"
import { useActivationConnection } from "@/hooks/useActivationConnection"
import { useActivationStore } from "@/store/activationStore"

export function DashboardPage() {
  const { activationId } = useParams<{ activationId: string }>()
  const reset = useActivationStore(s => s.reset)
  const setActivationId = useActivationStore(s => s.setActivationId)

  useEffect(() => {
    if (activationId) setActivationId(activationId)
    return () => reset()
  }, [activationId, setActivationId, reset])

  useActivationConnection(activationId ?? null)

  return (
    <LayoutGroup>
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <AppChrome />
      <KPIStrip />
      <main className="flex-1 max-w-7xl mx-auto w-full px-6 py-6 grid grid-cols-3 gap-6">
        <div className="col-span-2">
          <AgentGrid />
        </div>
        <div className="col-span-1">
          <ExceptionQueue />
        </div>
        <PostCompletionPanels />
      </main>
      <ExceptionDrawer />
      <ResultDrawerRouter />
      <CompletionSummary />
    </div>
    </LayoutGroup>
  )
}
