import { Calculator, TrendingDown } from "lucide-react"
import { useActivationStore } from "@/store/activationStore"

export function BudgetNegotiationPanel() {
  const budget = useActivationStore(s => s.budget) as any
  if (!budget) return null

  const fmt = (n: number) => `$${(n / 1_000_000).toFixed(2)}M`
  const siteBudgets: any[] = budget.site_budgets ?? []
  const over = siteBudgets.filter((s: any) => s.variance_from_benchmark_pct > 5)

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-8 h-8 rounded-lg bg-amber-50 flex items-center justify-center">
          <Calculator className="w-4 h-4 text-amber-600" />
        </div>
        <div>
          <h3 className="font-semibold text-navy text-sm">Budget Negotiation</h3>
          <p className="text-xs text-gray-500">Send opening proposals to site finance contacts</p>
        </div>
      </div>

      <div className="bg-amber-50 rounded-lg p-3 mb-4 flex items-center gap-3">
        <TrendingDown className="w-5 h-5 text-amber-600 flex-shrink-0" />
        <div>
          <div className="text-sm font-bold text-amber-700">
            {fmt(budget.savings_vs_baseline_usd ?? 0)} saved ({(budget.savings_vs_baseline_pct ?? 0).toFixed(1)}%)
          </div>
          <div className="text-xs text-amber-600">vs CRO baseline of {fmt(budget.cro_baseline_cost_usd ?? 0)}</div>
        </div>
      </div>

      {over.length > 0 && (
        <div className="mb-3">
          <p className="text-xs font-semibold text-gray-600 mb-1.5">{over.length} sites above benchmark (+5%)</p>
          <div className="space-y-1">
            {over.slice(0, 3).map((s: any) => (
              <div key={s.site_id} className="flex items-center justify-between text-xs">
                <span className="text-gray-700 truncate">{s.site_name}</span>
                <span className="text-red-600 font-semibold ml-2 flex-shrink-0">
                  +{s.variance_from_benchmark_pct.toFixed(1)}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <button
        onClick={() => alert("In production, sends budget proposals to each site's finance contact via IQVIA platform.")}
        className="w-full py-2 text-xs font-semibold bg-amber-500 text-white rounded-lg hover:bg-amber-600 transition-colors"
      >
        Send Opening Proposals →
      </button>
    </div>
  )
}
