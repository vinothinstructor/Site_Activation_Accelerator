import { TrendingDown, TrendingUp } from "lucide-react"
import { Drawer } from "@/components/Drawer"
import { InfoIcon } from "@/components/InfoIcon"
import { useActivationStore } from "@/store/activationStore"
import { ThoughtLogSection } from "./ThoughtLogSection"

export function BudgetResultDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const result = useActivationStore(s => s.budget) as any
  if (!result) return null

  const fmt = (n: number) => `$${(n / 1_000_000).toFixed(2)}M`
  const fmtK = (n: number) => `$${(n / 1_000).toFixed(0)}K`

  return (
    <Drawer
      open={open}
      onClose={onClose}
      headerEyebrow="Budget Agent · Result"
      title={<span className="flex items-center gap-2">Total program cost {fmt(result.total_program_cost_usd ?? 0)} <InfoIcon id="result-budget" className="text-white/60" /></span>}
      subtitle={`Saved ${fmt(result.savings_vs_baseline_usd ?? 0)} vs CRO baseline (${(result.savings_vs_baseline_pct ?? 0).toFixed(1)}% under)`}
    >
      <section className="mb-6">
        <div className="bg-gradient-to-br from-amber-50 to-white border border-amber-200 rounded-lg p-5 mb-4">
          <p className="text-sm text-gray-700 leading-relaxed">{result.summary}</p>
        </div>
        <div className="grid grid-cols-3 gap-3">
          <div className="bg-gray-50 rounded p-3">
            <div className="text-xs uppercase tracking-wide text-gray-500 mb-1">CRO Baseline</div>
            <div className="text-2xl font-bold text-gray-700">{fmt(result.cro_baseline_cost_usd ?? 0)}</div>
          </div>
          <div className="bg-navy/5 rounded p-3">
            <div className="text-xs uppercase tracking-wide text-gray-500 mb-1">Agent Total</div>
            <div className="text-2xl font-bold text-navy">{fmt(result.total_program_cost_usd ?? 0)}</div>
          </div>
          <div className="bg-amber-50 rounded p-3">
            <div className="text-xs uppercase tracking-wide text-gray-500 mb-1">Savings</div>
            <div className="text-2xl font-bold text-amber-600">{fmt(result.savings_vs_baseline_usd ?? 0)}</div>
          </div>
        </div>
      </section>

      <section className="mb-6">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Per-Site Budget
        </h3>
        <div className="border border-gray-200 rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 border-b">
                <th className="px-3 py-2 text-left text-xs uppercase tracking-wide text-gray-500 font-semibold">Site</th>
                <th className="px-3 py-2 text-left text-xs uppercase tracking-wide text-gray-500 font-semibold">Country</th>
                <th className="px-3 py-2 text-right text-xs uppercase tracking-wide text-gray-500 font-semibold">Total</th>
                <th className="px-3 py-2 text-right text-xs uppercase tracking-wide text-gray-500 font-semibold">vs Benchmark</th>
              </tr>
            </thead>
            <tbody>
              {(result.site_budgets ?? []).map((sb: any) => (
                <tr key={sb.site_id} className="border-b last:border-b-0 hover:bg-gray-50">
                  <td className="px-3 py-2 font-medium text-navy">{sb.site_name}</td>
                  <td className="px-3 py-2 text-gray-600">{sb.country}</td>
                  <td className="px-3 py-2 text-right font-semibold">{fmtK(sb.total_cost_usd ?? 0)}</td>
                  <td className="px-3 py-2 text-right">
                    <span className={`inline-flex items-center gap-1 font-semibold ${
                      (sb.variance_from_benchmark_pct ?? 0) > 0 ? "text-status-blocked" : "text-status-done"
                    }`}>
                      {(sb.variance_from_benchmark_pct ?? 0) > 0
                        ? <TrendingUp className="w-3 h-3" />
                        : <TrendingDown className="w-3 h-3" />
                      }
                      {Math.abs(sb.variance_from_benchmark_pct ?? 0).toFixed(1)}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <ThoughtLogSection agent="budget" />
    </Drawer>
  )
}
