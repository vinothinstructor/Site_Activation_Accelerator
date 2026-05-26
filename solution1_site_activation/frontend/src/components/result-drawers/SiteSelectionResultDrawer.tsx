import { Globe, Star } from "lucide-react"
import { Drawer } from "@/components/Drawer"
import { InfoIcon } from "@/components/InfoIcon"
import { useActivationStore } from "@/store/activationStore"
import { ThoughtLogSection } from "./ThoughtLogSection"

export function SiteSelectionResultDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const result = useActivationStore(s => s.siteSelection) as any
  if (!result) return null

  return (
    <Drawer
      open={open}
      onClose={onClose}
      headerEyebrow="Site Selection Agent · Result"
      title={<span className="flex items-center gap-2">14 sites selected across {Object.keys(result.country_distribution ?? {}).length} countries <InfoIcon id="result-site-selection" className="text-white/60" /></span>}
      subtitle={`Therapeutic area detected: ${result.therapeutic_area_detected}`}
    >
      <section className="mb-6">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Country Distribution
        </h3>
        <div className="flex flex-wrap gap-2">
          {Object.entries(result.country_distribution ?? {}).map(([country, count]) => (
            <span key={country} className="px-3 py-1.5 bg-navy/5 text-navy text-sm font-semibold rounded-md flex items-center gap-2">
              <Globe className="w-3.5 h-3.5" />
              {country}: {count as number}
            </span>
          ))}
        </div>
      </section>

      <section className="mb-6">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Ranked Sites
        </h3>
        <div className="space-y-3">
          {(result.ranked_sites ?? []).map((site: any) => (
            <SiteCard key={site.site_id} site={site} />
          ))}
        </div>
      </section>

      <ThoughtLogSection agent="site_selection" />
    </Drawer>
  )
}

function SiteCard({ site }: { site: any }) {
  return (
    <div className="border border-gray-200 rounded-lg p-4 hover:border-teal/40 transition-colors">
      <div className="flex items-start justify-between gap-3 mb-2">
        <div className="flex items-center gap-2">
          <span className="bg-navy text-white text-xs font-bold rounded-md w-6 h-6 flex items-center justify-center flex-shrink-0">
            {site.rank}
          </span>
          <div>
            <div className="font-semibold text-navy">{site.name}</div>
            <div className="text-xs text-gray-500">
              {site.city}, {site.country} · PI: {site.principal_investigator}
            </div>
          </div>
        </div>
        <div className="text-right flex-shrink-0">
          <div className="text-2xl font-bold text-teal">{site.score}</div>
          <div className="text-[10px] uppercase text-gray-400 tracking-wide">Score</div>
        </div>
      </div>
      <div className="text-sm text-gray-700 leading-relaxed">{site.reasoning}</div>
      <div className="mt-2 flex items-center gap-2 text-xs text-gray-500">
        {site.avacare_network_member && (
          <span className="px-2 py-0.5 bg-teal/10 text-teal rounded font-semibold flex items-center gap-1">
            <Star className="w-3 h-3" />
            Avacare
          </span>
        )}
        <span>{site.past_trial_count} prior trials</span>
        <span>·</span>
        <span>{Math.round((site.avg_enrollment_performance ?? 0) * 100)}% enrollment</span>
      </div>
    </div>
  )
}
