import { useState } from "react"
import { Info } from "lucide-react"

type InfoEntry = {
  title: string
  demo_mock: string
  demo_cached?: string
  production: string
}

const INFO_ENTRIES: Record<string, InfoEntry> = {
  "kpi-day": {
    title: "Day of Trial",
    demo_mock: "Simulated based on 56-day activation timeline. Updates as agents complete.",
    production: "Calculated from site activation start date to projected first patient visit.",
  },
  "kpi-cost-saved": {
    title: "Cost Saved",
    demo_mock: "Mock savings calculated against a synthetic CRO baseline of $4.2M.",
    production: "Actual savings vs GrantPlan benchmark rates for each country and procedure type.",
  },
  "kpi-activation": {
    title: "Activation Progress",
    demo_mock: "Percentage of the 6 AI agents that have completed their tasks.",
    production: "Weighted completion score across all activation milestones.",
  },
  "agent-site-selection": {
    title: "Site Selection Agent",
    demo_mock: "Scores 14 Avacare Network sites using mock capability and feasibility data.",
    demo_cached: "Uses cached LLM response from a prior live run.",
    production: "Queries live Avacare Network database, runs AI scoring against IQVIA benchmarks.",
  },
  "agent-feasibility": {
    title: "Feasibility Agent",
    demo_mock: "Generates synthetic risk flags for the selected site portfolio.",
    demo_cached: "Replays cached feasibility analysis.",
    production: "Performs real-time patient recruitment modeling and competing trial analysis.",
  },
  "agent-contract": {
    title: "Contract Agent",
    demo_mock: "Applies mock CTA deviations per country legal templates.",
    demo_cached: "Uses cached redline decisions.",
    production: "Compares site-proposed terms against IQVIA master CTA using GPT-4o.",
  },
  "agent-budget": {
    title: "Budget Agent",
    demo_mock: "Calculates budgets against synthetic GrantPlan benchmarks.",
    demo_cached: "Replays cached budget calculations.",
    production: "Pulls live GrantPlan rates, negotiates fair market value per procedure.",
  },
  "agent-regulatory": {
    title: "Regulatory Agent",
    demo_mock: "Generates mock submission checklists for each country.",
    demo_cached: "Uses cached regulatory analysis.",
    production: "Checks live regulatory databases for country-specific submission requirements.",
  },
  "agent-irb": {
    title: "IRB Agent",
    demo_mock: "Creates mock ICF localizations for each country's languages.",
    demo_cached: "Replays cached ICF generation.",
    production: "Generates ICFs using live IRB templates and country-specific language requirements.",
  },
  "exception-cta-deviation": {
    title: "CTA Deviation Exception",
    demo_mock: "Triggered for Japan (JP) sites with major deviations requiring legal review.",
    production: "Triggered when AI confidence is below threshold or deviation severity is MAJOR.",
  },
  "result-site-selection": {
    title: "Site Rankings",
    demo_mock: "14 mock Avacare Network sites ranked by synthetic capability scores.",
    production: "Live-ranked sites from Avacare Network based on patient population, PI experience, and infrastructure.",
  },
  "result-contract": {
    title: "CTA Redlines",
    demo_mock: "Mock redlines applied per country legal template rules.",
    production: "AI-generated redlines compared against IQVIA master CTA using contract intelligence.",
  },
  "result-budget": {
    title: "Budget Breakdown",
    demo_mock: "Synthetic per-procedure costs benchmarked against GrantPlan medians.",
    production: "Live GrantPlan benchmarks with country-specific fair market value analysis.",
  },
  "landing-powered-by": {
    title: "Powered by IQVIA Assets",
    demo_mock: "Demo uses mock data representing Avacare Network, GrantPlan, and regulatory databases.",
    production: "Live integrations with Avacare Network (14,000+ sites), GrantPlan, and IQVIA regulatory intelligence.",
  },
  "landing-recent": {
    title: "Recent Activations",
    demo_mock: "Sample activation records shown for demonstration purposes.",
    production: "Your organization's real activation history from the IQVIA platform.",
  },
  "completion-download": {
    title: "Download Package",
    demo_mock: "Downloads a ZIP with all HTML documents generated from mock data.",
    production: "Full activation package including signed CTAs, regulatory filings, and financial summaries.",
  },
  "completion-send-sponsor": {
    title: "Send to Sponsor",
    demo_mock: "Demo action — no email is sent.",
    production: "Sends the activation package to the sponsor's regulatory affairs team via IQVIA Vault.",
  },
}

export function InfoIcon({ id, className = "" }: { id: string; className?: string }) {
  const entry = INFO_ENTRIES[id]
  const [visible, setVisible] = useState(false)

  if (!entry) return null

  return (
    <div
      className={`relative inline-flex ${className}`}
      onMouseEnter={() => setVisible(true)}
      onMouseLeave={() => setVisible(false)}
    >
      <button
        className="text-gray-400 hover:text-gray-600 transition-colors"
        aria-label={`Info: ${entry.title}`}
      >
        <Info className="w-3.5 h-3.5" />
      </button>

      {visible && (
        <div className="absolute left-1/2 -translate-x-1/2 top-full mt-2 z-50 w-72 bg-white rounded-lg shadow-xl border border-gray-200 text-xs p-3">
          {/* Arrow pointing up toward the icon */}
          <div className="absolute left-1/2 -translate-x-1/2 -top-1 w-2 h-2 bg-white border-l border-t border-gray-200 rotate-45" />
          <p className="font-semibold text-navy mb-2">{entry.title}</p>
          <div className="space-y-2">
            <div>
              <span className="font-medium text-gray-500 uppercase tracking-wide text-[10px]">Demo (Mock)</span>
              <p className="text-gray-700 mt-0.5">{entry.demo_mock}</p>
            </div>
            {entry.demo_cached && (
              <div>
                <span className="font-medium text-gray-500 uppercase tracking-wide text-[10px]">Demo (Cached/Live)</span>
                <p className="text-gray-700 mt-0.5">{entry.demo_cached}</p>
              </div>
            )}
            <div>
              <span className="font-medium text-gray-500 uppercase tracking-wide text-[10px]">Production</span>
              <p className="text-gray-700 mt-0.5">{entry.production}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
