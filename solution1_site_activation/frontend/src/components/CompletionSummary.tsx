import { useState, useEffect } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { CheckCircle2, Download, Calendar } from "lucide-react"
import { useActivationStore } from "@/store/activationStore"
import { InfoIcon } from "@/components/InfoIcon"
import { easing, duration as durations } from "@/lib/motion"

export function CompletionSummary() {
  const kpis = useActivationStore(s => s.kpis)
  const activationId = useActivationStore(s => s.activationId)
  const agentStatuses = useActivationStore(s => s.agentStatuses)
  const contract = useActivationStore(s => s.contract) as any
  const exceptions = useActivationStore(s => s.exceptions)

  const allDone = Object.values(agentStatuses).every(s => s?.state === "done")
  const [open, setOpen] = useState(false)
  const [dismissed, setDismissed] = useState(false)

  // Reset when a new activation starts
  useEffect(() => {
    setOpen(false)
    setDismissed(false)
  }, [activationId])

  useEffect(() => {
    if (allDone && !dismissed) {
      const t = setTimeout(() => setOpen(true), 1200)
      return () => clearTimeout(t)
    }
  }, [allDone, dismissed])

  if (!allDone || dismissed) return null

  const handleClose = () => {
    setOpen(false)
    setDismissed(true)
  }

  const fmt = (n: number) => `$${(n / 1_000_000).toFixed(2)}M`

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/40 z-50"
            onClick={handleClose}
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.92, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.92, y: 20 }}
            transition={{ duration: durations.medium, ease: easing.emphasis }}
            className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none"
          >
            <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full pointer-events-auto overflow-hidden">
              {/* Hero header */}
              <div className="bg-gradient-to-br from-navy via-navy to-teal text-white p-8 relative overflow-hidden">
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: 0.2, duration: 0.4, ease: "backOut" }}
                  className="w-16 h-16 rounded-full bg-white/15 flex items-center justify-center mb-4"
                >
                  <CheckCircle2 className="w-9 h-9" />
                </motion.div>
                <h2 className="text-2xl font-bold mb-2">Site Activation Complete</h2>
                <p className="text-white/80 text-sm">
                  All 6 agents finished successfully. Activation package is ready to ship.
                </p>
              </div>

              {/* Big numbers */}
              <div className="grid grid-cols-3 divide-x border-b">
                <SummaryStat label="Sites Activated" value="14" sublabel="across 6 countries" />
                <SummaryStat
                  label="Cost Saved"
                  value={kpis ? fmt(kpis.cost_saved_usd) : "—"}
                  sublabel="vs CRO baseline"
                  highlight
                />
                <SummaryStat
                  label="Days Saved"
                  value={kpis ? `${kpis.days_saved}` : "—"}
                  sublabel="vs sequential"
                />
              </div>

              {/* Deliverables */}
              <div className="p-6">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-3">
                  Activation Package Contents
                </h3>
                <div className="space-y-2 mb-6">
                  <Deliverable text="14 ranked site profiles with selection reasoning" />
                  <Deliverable text={`${contract?.redlines?.length ?? 14} redlined Clinical Trial Agreements`} />
                  <Deliverable text="Per-site budget breakdowns with benchmark variance" />
                  <Deliverable text="Country-level regulatory submission checklists" />
                  <Deliverable text="Localized ICF templates per country" />
                  <Deliverable text={`${exceptions.length} exception decision audit trail`} />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="relative">
                    <motion.a
                      href={activationId ? `/api/activations/${activationId}/package` : "#"}
                      download
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={{ duration: durations.micro }}
                      className="flex items-center justify-center gap-2 px-4 py-3 bg-navy text-white font-semibold rounded-lg hover:bg-navy/90 transition-colors text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
                    >
                      <Download className="w-4 h-4" />
                      Download Package
                    </motion.a>
                    <div className="absolute top-1.5 right-1.5">
                      <InfoIcon id="completion-download" className="text-white/60" />
                    </div>
                  </div>
                  <div className="relative">
                    <motion.button
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={{ duration: durations.micro }}
                      onClick={() => alert("In production, sends the activation package to the sponsor team and schedules site initiation visits.")}
                      className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-teal text-white font-semibold rounded-lg hover:bg-teal/90 transition-colors text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
                    >
                      <Calendar className="w-4 h-4" />
                      Send to Sponsor
                    </motion.button>
                    <div className="absolute top-1.5 right-1.5">
                      <InfoIcon id="completion-send-sponsor" className="text-white/60" />
                    </div>
                  </div>
                </div>

                <button
                  onClick={handleClose}
                  className="w-full mt-3 text-xs text-gray-500 hover:text-navy py-2 transition-colors"
                >
                  Continue exploring dashboard →
                </button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}

function SummaryStat({ label, value, sublabel, highlight = false }: {
  label: string
  value: string
  sublabel: string
  highlight?: boolean
}) {
  return (
    <div className="p-5 text-center">
      <div className="text-xs uppercase tracking-wide text-gray-500 mb-1">{label}</div>
      <div className={`text-3xl font-bold mb-1 ${highlight ? "text-amber-500" : "text-navy"}`}>
        {value}
      </div>
      <div className="text-xs text-gray-400">{sublabel}</div>
    </div>
  )
}

function Deliverable({ text }: { text: string }) {
  return (
    <div className="flex items-start gap-2 text-sm">
      <CheckCircle2 className="w-4 h-4 text-status-done mt-0.5 flex-shrink-0" />
      <span className="text-gray-700">{text}</span>
    </div>
  )
}
