import { ShieldCheck, Circle } from "lucide-react"
import { useActivationStore } from "@/store/activationStore"

const STATUS_COLOR: Record<string, string> = {
  green: "text-green-600",
  amber: "text-amber-500",
  red: "text-red-600",
}

const STATUS_LABEL: Record<string, string> = {
  green: "On Track",
  amber: "At Risk",
  red: "Blocked",
}

export function RegulatorySubmissionPanel() {
  const regulatory = useActivationStore(s => s.regulatory) as any
  if (!regulatory) return null

  const countries: any[] = regulatory.country_statuses ?? []

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-8 h-8 rounded-lg bg-green-50 flex items-center justify-center">
          <ShieldCheck className="w-4 h-4 text-green-600" />
        </div>
        <div>
          <h3 className="font-semibold text-navy text-sm">Regulatory Submissions</h3>
          <p className="text-xs text-gray-500">File with national health authorities</p>
        </div>
      </div>

      <div className="flex items-center gap-4 mb-4 text-sm">
        <span className="font-semibold text-green-600">{regulatory.countries_on_track ?? 0} on track</span>
        <span className="text-gray-400">·</span>
        <span className="text-gray-600">{regulatory.total_countries ?? 0} total countries</span>
      </div>

      <div className="space-y-1.5 mb-4">
        {countries.map((c: any) => (
          <div key={c.country} className="flex items-center justify-between text-xs">
            <span className="text-gray-700">{c.country_name}</span>
            <span className={`flex items-center gap-1 font-semibold ${STATUS_COLOR[c.overall_status] ?? "text-gray-500"}`}>
              <Circle className="w-2 h-2 fill-current" />
              {STATUS_LABEL[c.overall_status] ?? c.overall_status}
            </span>
          </div>
        ))}
      </div>

      <button
        onClick={() => alert("In production, files regulatory submissions with each country's health authority via IQVIA regulatory platform.")}
        className="w-full py-2 text-xs font-semibold bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
      >
        File Submissions →
      </button>
    </div>
  )
}
