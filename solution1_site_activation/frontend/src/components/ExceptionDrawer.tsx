import { useState, useEffect } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { X } from "lucide-react"
import { useActivationStore } from "@/store/activationStore"
import { CTADiffView } from "./CTADiffView"
import { InfoIcon } from "./InfoIcon"
import { api } from "@/lib/api"
import { easing, duration } from "@/lib/motion"

const btnTransition = { duration: 0.15, ease: easing.standard }

export function ExceptionDrawer() {
  const exception = useActivationStore(s =>
    s.exceptions.find(e => e.exception_id === s.openedExceptionId)
  )
  const closeException = useActivationStore(s => s.closeException)
  const resolvingId = useActivationStore(s => s.resolvingExceptionId)
  const setResolving = useActivationStore(s => s.setResolving)
  const activationId = useActivationStore(s => s.activationId)

  const isResolving = exception ? resolvingId === exception.exception_id : false

  const [modifyMode, setModifyMode] = useState(false)
  const [deviationEdits, setDeviationEdits] = useState<Record<string, string>>({})

  useEffect(() => {
    setModifyMode(false)
    setDeviationEdits({})
  }, [exception?.exception_id])

  async function resolve(action: "approve" | "modify" | "reject", payload: Record<string, unknown> = {}) {
    if (!exception || !activationId) return
    setResolving(exception.exception_id)
    try {
      await api.resolveException(activationId, exception.exception_id, { action, payload })
    } catch (e) {
      console.error(e)
      setResolving(null)
    }
  }

  function handleDeviationEdit(clauseId: string, text: string) {
    setDeviationEdits(prev => ({ ...prev, [clauseId]: text }))
  }

  const editedCount = Object.keys(deviationEdits).length
  const totalDeviations = exception?.payload.deviations.length ?? 0

  return (
    <AnimatePresence>
      {exception && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: duration.short }}
            className="fixed inset-0 bg-black/30 z-40"
            onClick={closeException}
          />
          <motion.div
            layoutId={`exception-card-${exception.exception_id}`}
            layout
            transition={{
              layout: { duration: duration.medium, ease: easing.enter },
            }}
            className="fixed top-0 right-0 h-full w-[800px] max-w-full bg-white z-50 shadow-2xl flex flex-col"
          >
            <header className="px-6 py-4 border-b bg-navy text-white flex-shrink-0">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-1.5 text-xs uppercase tracking-wide text-white/70 mb-1">
                    Exception · {exception.severity}
                    <InfoIcon id="exception-cta-deviation" className="text-white/50" />
                  </div>
                  <h2 className="text-lg font-bold leading-snug">{exception.title}</h2>
                  <div className="mt-1 text-sm text-white/80 leading-relaxed">{exception.description}</div>
                </div>
                <button
                  onClick={closeException}
                  className="text-white/70 hover:text-white p-1 -mt-1 flex-shrink-0 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-1"
                  aria-label="Close"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </header>

            {modifyMode && (
              <div className="px-6 py-3 bg-teal/10 border-b border-teal/30 text-sm text-navy flex-shrink-0">
                <strong>Modify mode:</strong> click the edit icon on each deviation to revise the proposed text.
              </div>
            )}

            <div className="flex-1 overflow-auto p-6">
              <CTADiffView
                payload={exception.payload}
                modifyMode={modifyMode}
                deviationEdits={deviationEdits}
                onDeviationEdit={handleDeviationEdit}
              />
            </div>

            <footer className="px-6 py-4 border-t bg-gray-50 flex-shrink-0">
              <div className="flex items-center justify-between gap-4">
                <p className="text-xs text-gray-500 italic max-w-sm flex-1">{exception.suggested_action}</p>
                {modifyMode ? (
                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span className="text-xs text-gray-500">{editedCount} of {totalDeviations} edited</span>
                    <motion.button
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={btnTransition}
                      onClick={() => setModifyMode(false)}
                      disabled={isResolving}
                      className="px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-200 rounded transition-colors disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
                    >
                      Cancel
                    </motion.button>
                    <motion.button
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={btnTransition}
                      onClick={() => resolve("modify", { deviation_edits: deviationEdits })}
                      disabled={isResolving || editedCount === 0}
                      className="px-4 py-2 text-sm font-semibold bg-teal text-white rounded hover:bg-teal/90 transition-colors disabled:opacity-50 flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
                    >
                      {isResolving && (
                        <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      )}
                      Submit Modifications
                    </motion.button>
                  </div>
                ) : (
                  <div className="flex items-center gap-3 flex-shrink-0">
                    <motion.button
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={btnTransition}
                      onClick={() => resolve("reject")}
                      disabled={isResolving}
                      className="px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-200 rounded transition-colors disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
                    >
                      Reject
                    </motion.button>
                    <motion.button
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={btnTransition}
                      onClick={() => setModifyMode(true)}
                      disabled={isResolving}
                      className="px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-200 rounded transition-colors disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
                    >
                      Modify
                    </motion.button>
                    <motion.button
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      transition={btnTransition}
                      onClick={() => resolve("approve")}
                      disabled={isResolving}
                      className="px-6 py-2 text-sm font-semibold bg-status-done text-white rounded hover:bg-green-600 transition-colors disabled:opacity-50 flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-green-500 focus-visible:ring-offset-2"
                    >
                      {isResolving && (
                        <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      )}
                      Approve
                    </motion.button>
                  </div>
                )}
              </div>
            </footer>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}
