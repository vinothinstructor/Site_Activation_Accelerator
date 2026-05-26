import { ArrowLeft, Download } from "lucide-react"
import { useNavigate } from "react-router-dom"
import { useActivationStore } from "@/store/activationStore"
import { LLMModeToggle } from "@/components/LLMModeToggle"

export function AppChrome() {
  const isConnected = useActivationStore(s => s.isConnected)
  const activationId = useActivationStore(s => s.activationId)
  const siteSelection = useActivationStore(s => s.siteSelection) as { therapeutic_area_detected?: string } | null
  const agentStatuses = useActivationStore(s => s.agentStatuses)
  const reset = useActivationStore(s => s.reset)
  const navigate = useNavigate()

  const isComplete = activationId &&
    Object.keys(agentStatuses).length === 6 &&
    Object.values(agentStatuses).every(s => s?.state === "done")

  const handleBack = () => {
    reset()
    navigate("/")
  }

  const handleDownload = async () => {
    if (!activationId) return
    try {
      const res = await fetch(`/api/activations/${activationId}/package`)
      if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
      const blob = await res.blob()
      const dispo = res.headers.get("Content-Disposition")
      const match = dispo?.match(/filename="(.+?)"/)
      const filename = match?.[1] || `activation_package_${activationId.slice(0, 8)}.zip`
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    } catch (err) {
      console.error("Download failed:", err)
      alert(`Download failed: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  return (
    <header className="bg-navy text-white px-6 py-3 flex items-center justify-between shadow-md">
      <div className="flex items-center gap-3">
        <div className={`w-2.5 h-2.5 rounded-full flex-shrink-0 ${
          isConnected ? "bg-teal animate-pulse" : "bg-status-blocked"
        }`} />
        <button
          onClick={handleBack}
          className="font-semibold hover:text-white/80 transition-colors"
        >
          IQVIA · Site Activation Accelerator
        </button>
        {activationId && (
          <>
            <span className="text-white/40">|</span>
            <span className="text-sm text-white/70 font-mono">{activationId.slice(0, 8)}</span>
          </>
        )}
        {siteSelection?.therapeutic_area_detected && (
          <>
            <span className="text-white/40">|</span>
            <span className="text-sm text-white/70 capitalize">{siteSelection.therapeutic_area_detected}</span>
          </>
        )}
      </div>
      <div className="flex items-center gap-2">
        <LLMModeToggle />
        {isComplete && (
          <button
            onClick={handleDownload}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-teal hover:bg-teal/90 text-white rounded transition-colors"
            title="Download activation package as ZIP"
          >
            <Download className="w-3.5 h-3.5" />
            Download package
          </button>
        )}
        {activationId && (
          <button
            onClick={handleBack}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white/80 hover:text-white hover:bg-white/10 rounded transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            New Site Activation
          </button>
        )}
      </div>
    </header>
  )
}
