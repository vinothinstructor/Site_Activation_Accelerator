import { AlertTriangle } from "lucide-react"
import { Drawer } from "@/components/Drawer"
import { useActivationStore } from "@/store/activationStore"
import { ThoughtLogSection } from "./ThoughtLogSection"

export function FeasibilityResultDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const result = useActivationStore(s => s.feasibility) as any
  if (!result) return null

  const severityColor: Record<string, string> = {
    high: "border-red-300 bg-red-50 text-red-700",
    medium: "border-amber-300 bg-amber-50 text-amber-700",
    low: "border-gray-300 bg-gray-50 text-gray-700",
  }

  const overallColor: Record<string, string> = {
    high: "text-status-done",
    moderate: "text-amber-500",
    low: "text-status-blocked",
  }

  return (
    <Drawer
      open={open}
      onClose={onClose}
      headerEyebrow="Feasibility Agent · Result"
      title="Feasibility Assessment"
      subtitle={`Overall: ${result.overall_feasibility} · ${(result.risk_flags ?? []).length} risk flag(s)`}
    >
      <section className="mb-6">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Summary
        </h3>
        <div className="bg-gray-50 border-l-4 border-teal p-4 rounded-r">
          <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">
            {result.summary}
          </p>
        </div>
      </section>

      <section className="mb-6">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Overall Feasibility
        </h3>
        <div className={`text-3xl font-bold uppercase ${overallColor[result.overall_feasibility] ?? "text-navy"}`}>
          {result.overall_feasibility}
        </div>
      </section>

      {(result.risk_flags ?? []).length > 0 && (
        <section className="mb-6">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
            Risk Flags
          </h3>
          <div className="space-y-2">
            {result.risk_flags.map((flag: any, i: number) => (
              <div key={i} className={`border-l-4 rounded-r p-3 ${severityColor[flag.severity] ?? severityColor.low}`}>
                <div className="flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <div className="flex-1">
                    <div className="font-semibold text-sm capitalize">
                      {String(flag.risk_type).replace(/_/g, " ")} · {flag.severity}
                    </div>
                    <div className="text-xs mt-1">Site: {flag.site_id}</div>
                    <div className="text-sm mt-1">{flag.note}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      <ThoughtLogSection agent="feasibility" />
    </Drawer>
  )
}
