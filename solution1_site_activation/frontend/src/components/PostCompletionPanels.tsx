import { motion, AnimatePresence } from "framer-motion"
import { useActivationStore } from "@/store/activationStore"
import { ContractExecutionPanel } from "./ContractExecutionPanel"
import { BudgetNegotiationPanel } from "./BudgetNegotiationPanel"
import { RegulatorySubmissionPanel } from "./RegulatorySubmissionPanel"
import { easing, duration as durations } from "@/lib/motion"

export function PostCompletionPanels() {
  const agentStatuses = useActivationStore(s => s.agentStatuses)
  const allDone = Object.values(agentStatuses).every(s => s?.state === "done")

  return (
    <AnimatePresence>
      {allDone && (
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: 8 }}
          transition={{ duration: durations.medium, ease: easing.enter, delay: 0.4 }}
          className="col-span-3 mt-2"
        >
          <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-3">
            Next Steps — Post-Activation Workflow
          </h2>
          <div className="grid grid-cols-3 gap-4">
            <ContractExecutionPanel />
            <BudgetNegotiationPanel />
            <RegulatorySubmissionPanel />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
