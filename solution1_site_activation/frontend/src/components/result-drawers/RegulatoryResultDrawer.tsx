import { CheckCircle2, Clock, AlertCircle } from "lucide-react"
import { Drawer } from "@/components/Drawer"
import { useActivationStore } from "@/store/activationStore"
import { ThoughtLogSection } from "./ThoughtLogSection"

export function RegulatoryResultDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const result = useActivationStore(s => s.regulatory) as any
  if (!result) return null

  return (
    <Drawer
      open={open}
      onClose={onClose}
      headerEyebrow="Regulatory Agent · Result"
      title={`${result.countries_on_track ?? 0} of ${result.total_countries ?? 0} countries on track`}
    >
      <section className="space-y-3">
        {(result.country_statuses ?? []).map((cs: any) => (
          <div key={cs.country} className="border border-gray-200 rounded-lg p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="font-semibold text-navy">{cs.country_name}</div>
              <RegulatoryStatusPill status={cs.overall_status} />
            </div>
            <div className="space-y-1.5">
              {(cs.checklist ?? []).map((item: any, i: number) => (
                <ChecklistItem key={i} item={item} />
              ))}
            </div>
          </div>
        ))}
      </section>

      <div className="mt-6">
        <ThoughtLogSection agent="regulatory" />
      </div>
    </Drawer>
  )
}

function RegulatoryStatusPill({ status }: { status: string }) {
  const styles: Record<string, string> = {
    green: "bg-green-100 text-green-700",
    amber: "bg-amber-100 text-amber-700",
    red: "bg-red-100 text-red-700",
  }
  const label = status === "green" ? "On Track" : status === "amber" ? "Watch" : "At Risk"
  return (
    <span className={`px-2 py-0.5 text-xs font-semibold rounded uppercase ${styles[status] ?? styles.amber}`}>
      {label}
    </span>
  )
}

function ChecklistItem({ item }: { item: any }) {
  const Icon = item.status === "complete" ? CheckCircle2 :
               item.status === "in_progress" ? Clock : AlertCircle
  const iconColor = item.status === "complete" ? "text-status-done" :
                    item.status === "in_progress" ? "text-status-running" : "text-status-blocked"

  return (
    <div className="flex items-start gap-2 text-sm">
      <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${iconColor}`} />
      <div className="flex-1">
        <span className="font-medium">{item.item}</span>
        {item.note && <span className="text-gray-500 ml-2">— {item.note}</span>}
      </div>
      <span className="text-xs text-gray-400">{item.estimated_completion_days}d</span>
    </div>
  )
}
