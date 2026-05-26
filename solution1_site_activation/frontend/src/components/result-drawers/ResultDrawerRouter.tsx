import { useActivationStore } from "@/store/activationStore"
import { SiteSelectionResultDrawer } from "./SiteSelectionResultDrawer"
import { FeasibilityResultDrawer } from "./FeasibilityResultDrawer"
import { ContractResultDrawer } from "./ContractResultDrawer"
import { BudgetResultDrawer } from "./BudgetResultDrawer"
import { RegulatoryResultDrawer } from "./RegulatoryResultDrawer"
import { IRBResultDrawer } from "./IRBResultDrawer"

export function ResultDrawerRouter() {
  const openedAgent = useActivationStore(s => s.openedAgentResult)
  const closeAgentResult = useActivationStore(s => s.closeAgentResult)

  if (!openedAgent) return null

  const props = { open: true, onClose: closeAgentResult }

  switch (openedAgent) {
    case "site_selection": return <SiteSelectionResultDrawer {...props} />
    case "feasibility":    return <FeasibilityResultDrawer {...props} />
    case "contract":       return <ContractResultDrawer {...props} />
    case "budget":         return <BudgetResultDrawer {...props} />
    case "regulatory":     return <RegulatoryResultDrawer {...props} />
    case "irb":            return <IRBResultDrawer {...props} />
    default:               return null
  }
}
