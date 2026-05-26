import { useState } from "react"
import { ChevronDown, ChevronRight, CheckCircle2, AlertCircle, Pencil } from "lucide-react"
import { Drawer } from "@/components/Drawer"
import { InfoIcon } from "@/components/InfoIcon"
import { useActivationStore } from "@/store/activationStore"
import { ThoughtLogSection } from "./ThoughtLogSection"

export function ContractResultDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const result = useActivationStore(s => s.contract) as any
  if (!result) return null

  const redlines: any[] = result.redlines ?? []

  return (
    <Drawer
      open={open}
      onClose={onClose}
      headerEyebrow="Contract Agent · Result"
      title={<span className="flex items-center gap-2">{redlines.length} CTAs processed <InfoIcon id="result-contract" className="text-white/60" /></span>}
      subtitle={result.outcome_summary ?? `${redlines.length} redlined`}
    >
      <section className="mb-6">
        <div className="grid grid-cols-3 gap-3 mb-4">
          <Stat label="Total Processed" value={result.total_sites_processed ?? 0} />
          <Stat label="Required Review" value={(result.sites_with_exceptions ?? []).length} variant="amber" />
          <Stat label="Modified" value={result.sites_modified_count ?? 0} variant="teal" />
        </div>

        <div className="bg-gray-50 rounded-lg p-4 mb-4">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
            Outcome Breakdown
          </h3>
          <div className="space-y-2">
            <BreakdownRow
              count={result.sites_approved_count ?? 0}
              total={redlines.length}
              label="Approved (AI-proposed or operator-confirmed)"
              color="bg-status-done"
            />
            {(result.sites_modified_count ?? 0) > 0 && (
              <BreakdownRow
                count={result.sites_modified_count}
                total={redlines.length}
                label="Modified by operator"
                color="bg-teal"
              />
            )}
            {(result.sites_rejected_count ?? 0) > 0 && (
              <BreakdownRow
                count={result.sites_rejected_count}
                total={redlines.length}
                label="Flagged for manual handling"
                color="bg-status-blocked"
              />
            )}
          </div>
        </div>
      </section>

      <section className="mb-6">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Per-Site Redlines
        </h3>
        <div className="space-y-2">
          {redlines.map((rl: any) => (
            <RedlineRow key={rl.site_id} redline={rl} />
          ))}
        </div>
      </section>

      <ThoughtLogSection agent="contract" />
    </Drawer>
  )
}

function Stat({ label, value, variant = "navy" }: {
  label: string
  value: number
  variant?: "navy" | "teal" | "amber"
}) {
  const color = { navy: "text-navy", teal: "text-teal", amber: "text-amber-500" }[variant]
  return (
    <div className="bg-gray-50 rounded p-3">
      <div className="text-xs uppercase tracking-wide text-gray-500 mb-1">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
    </div>
  )
}

function BreakdownRow({ count, total, label, color }: {
  count: number
  total: number
  label: string
  color: string
}) {
  const pct = total > 0 ? (count / total) * 100 : 0
  return (
    <div className="flex items-center gap-3">
      <span className="text-sm font-bold text-navy w-8 flex-shrink-0">{count}</span>
      <div className="flex-1 h-2 bg-gray-200 rounded overflow-hidden">
        <div className={`h-full ${color} transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-600 w-52 flex-shrink-0">{label}</span>
    </div>
  )
}

function RedlineRow({ redline }: { redline: any }) {
  const [expanded, setExpanded] = useState(false)

  const statusConfig: Record<string, { Icon: any; color: string; label: string }> = {
    approved:                 { Icon: CheckCircle2, color: "text-status-done",    label: "Approved" },
    ai_default:               { Icon: CheckCircle2, color: "text-status-done",    label: "Auto-approved" },
    modified:                 { Icon: Pencil,       color: "text-teal",           label: "Modified" },
    rejected_manual_handling: { Icon: AlertCircle,  color: "text-status-blocked", label: "Manual handling" },
  }
  const cfg = statusConfig[redline.status] ?? statusConfig.approved
  const Icon = cfg.Icon

  const rowBorder =
    redline.status === "modified" ? "border-teal/40 bg-teal/5" :
    redline.status === "rejected_manual_handling" ? "border-red-200 bg-red-50/30" :
    "border-gray-200"

  return (
    <div className={`border rounded-lg overflow-hidden ${rowBorder}`}>
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-3 flex items-center gap-3 hover:bg-white/60 transition-colors text-left"
      >
        {expanded
          ? <ChevronDown className="w-4 h-4 text-gray-400 flex-shrink-0" />
          : <ChevronRight className="w-4 h-4 text-gray-400 flex-shrink-0" />
        }
        <Icon className={`w-4 h-4 flex-shrink-0 ${cfg.color}`} />
        <div className="flex-1 min-w-0">
          <div className="font-semibold text-sm text-navy truncate">{redline.site_name}</div>
          <div className="text-xs text-gray-500">
            {redline.country}
            {redline.deviations?.length > 0 && ` · ${redline.deviations.length} deviation(s)`}
          </div>
        </div>
        <span className={`text-xs uppercase font-semibold flex-shrink-0 ${cfg.color}`}>{cfg.label}</span>
      </button>

      {expanded && (
        <div className="px-4 py-3 border-t bg-white/40 space-y-2">
          <div className="text-sm text-gray-700">{redline.redline_summary}</div>

          {redline.status === "rejected_manual_handling" && (
            <div className="text-xs bg-red-50 border border-red-200 rounded p-2">
              <strong>Manual handling required:</strong> AI redlines were rejected. Legal team will draft
              contract amendments manually for this site.
            </div>
          )}

          {redline.status === "modified" && Object.keys(redline.operator_modifications ?? {}).length > 0 && (
            <div className="text-xs bg-teal/5 border border-teal/30 rounded p-2">
              <strong className="text-teal">Operator modifications applied to clauses:</strong>
              <ul className="mt-1 space-y-0.5 list-disc list-inside">
                {Object.keys(redline.operator_modifications).map((cid: string) => (
                  <li key={cid} className="text-gray-700 font-mono text-[10px]">{cid}</li>
                ))}
              </ul>
            </div>
          )}

          {(redline.deviations ?? []).map((dev: any) => (
            <div key={dev.clause_id} className="text-xs bg-white rounded p-2 border border-gray-200">
              <div className="font-semibold text-navy mb-1 flex items-center gap-2">
                {dev.clause_title}
                {redline.operator_modifications?.[dev.clause_id] && (
                  <span className="text-[10px] px-1.5 py-0.5 bg-teal text-white rounded font-semibold">
                    EDITED
                  </span>
                )}
              </div>
              <div className="text-gray-600 mb-1">{dev.reason}</div>
              {redline.operator_modifications?.[dev.clause_id] && (
                <div className="mt-1 pt-1 border-t border-gray-100">
                  <span className="text-[10px] uppercase tracking-wide text-teal font-semibold">
                    Operator text:
                  </span>
                  <div className="mt-0.5 text-gray-800 italic">
                    {redline.operator_modifications[dev.clause_id]}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
