import { FileText, CheckCircle2, Pencil, AlertTriangle } from "lucide-react"
import { useActivationStore } from "@/store/activationStore"

export function ContractExecutionPanel() {
  const contract = useActivationStore(s => s.contract) as any
  if (!contract) return null

  const approved = contract.sites_approved_count ?? 0
  const modified = contract.sites_modified_count ?? 0
  const rejected = contract.sites_rejected_count ?? 0
  const total = contract.total_sites_processed ?? 0

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-8 h-8 rounded-lg bg-navy/10 flex items-center justify-center">
          <FileText className="w-4 h-4 text-navy" />
        </div>
        <div>
          <h3 className="font-semibold text-navy text-sm">Contract Execution</h3>
          <p className="text-xs text-gray-500">Route redlined CTAs to DocuSign for e-signature</p>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2 mb-4">
        <div className="bg-green-50 rounded-lg p-2.5 text-center">
          <CheckCircle2 className="w-4 h-4 text-green-600 mx-auto mb-1" />
          <div className="text-xl font-bold text-green-700">{approved}</div>
          <div className="text-[10px] text-green-600 uppercase tracking-wide">Auto-approved</div>
        </div>
        <div className="bg-teal/10 rounded-lg p-2.5 text-center">
          <Pencil className="w-4 h-4 text-teal mx-auto mb-1" />
          <div className="text-xl font-bold text-teal">{modified}</div>
          <div className="text-[10px] text-teal uppercase tracking-wide">Modified</div>
        </div>
        <div className="bg-red-50 rounded-lg p-2.5 text-center">
          <AlertTriangle className="w-4 h-4 text-red-600 mx-auto mb-1" />
          <div className="text-xl font-bold text-red-700">{rejected}</div>
          <div className="text-[10px] text-red-600 uppercase tracking-wide">Manual Review</div>
        </div>
      </div>

      <p className="text-xs text-gray-500 mb-3">{total} sites processed · {contract.outcome_summary ?? ""}</p>

      <button
        onClick={() => alert("In production, routes all approved CTAs to DocuSign for e-signature.")}
        className="w-full py-2 text-xs font-semibold bg-navy text-white rounded-lg hover:bg-navy/90 transition-colors"
      >
        Send to DocuSign →
      </button>
    </div>
  )
}
