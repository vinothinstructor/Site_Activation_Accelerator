import { FileCheck, FileEdit, FileClock, Languages } from "lucide-react"
import { Drawer } from "@/components/Drawer"
import { useActivationStore } from "@/store/activationStore"
import { ThoughtLogSection } from "./ThoughtLogSection"

export function IRBResultDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const result = useActivationStore(s => s.irb) as any
  if (!result) return null

  return (
    <Drawer
      open={open}
      onClose={onClose}
      headerEyebrow="IRB Agent · Result"
      title={`${result.countries_ready ?? 0} ready · ${result.countries_pending ?? 0} pending`}
      subtitle={result.summary}
    >
      <section className="space-y-3">
        {(result.country_icf_statuses ?? []).map((cs: any) => {
          const Icon = cs.icf_status === "ready" ? FileCheck :
                      cs.icf_status === "draft" ? FileEdit : FileClock
          const iconColor = cs.icf_status === "ready" ? "text-status-done" :
                           cs.icf_status === "draft" ? "text-amber-500" : "text-gray-400"

          return (
            <div key={cs.country} className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-start gap-3">
                <Icon className={`w-5 h-5 mt-0.5 flex-shrink-0 ${iconColor}`} />
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="font-semibold text-navy">{cs.country}</span>
                    <span className="text-xs uppercase font-semibold px-2 py-0.5 rounded bg-gray-100">
                      {cs.icf_status}
                    </span>
                    <span className="text-xs text-gray-400">{cs.estimated_ready_days}d</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-gray-600 mb-2">
                    <Languages className="w-3.5 h-3.5" />
                    <span>{(cs.localizations ?? []).join(", ")}</span>
                  </div>
                  {cs.notes && (
                    <div className="text-sm text-gray-600">{cs.notes}</div>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </section>

      <div className="mt-6">
        <ThoughtLogSection agent="irb" />
      </div>
    </Drawer>
  )
}
