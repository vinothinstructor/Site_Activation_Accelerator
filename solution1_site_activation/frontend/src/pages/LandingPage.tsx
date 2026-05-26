import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { motion } from "framer-motion"
import {
  ArrowRight, Loader2, Building2, FileText, Calculator, ShieldCheck,
  ClipboardCheck, Scale, Sparkles, Rocket, CheckCircle2, Layers, Package,
} from "lucide-react"
import type { LucideIcon } from "lucide-react"
import { AppChrome } from "@/components/AppChrome"
import { api } from "@/lib/api"
import { useActivationStore } from "@/store/activationStore"

const COUNTRIES = ["US", "DE", "FR", "JP", "UK", "BR"]

export function LandingPage() {
  const navigate = useNavigate()
  const reset = useActivationStore(s => s.reset)
  const [synopsis, setSynopsis] = useState("")
  const [targetCountries, setTargetCountries] = useState<string[]>([...COUNTRIES])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const showJPTip = !targetCountries.includes("JP")

  async function loadDemo() {
    try {
      const text = await api.getDemoProtocol()
      setSynopsis(text)
    } catch {
      setError("Could not load demo protocol — is the backend running?")
    }
  }

  async function start() {
    if (!synopsis.trim() || targetCountries.length === 0) return
    setError(null)
    setLoading(true)
    reset()
    try {
      const { activation_id } = await api.startActivation({
        protocol_synopsis: synopsis,
        target_countries: targetCountries,
      })
      navigate(`/dashboard/${activation_id}`)
    } catch (e) {
      setError(e instanceof Error ? e.message : "Activation failed")
      setLoading(false)
    }
  }

  function toggleCountry(c: string) {
    setTargetCountries(prev =>
      prev.includes(c) ? prev.filter(x => x !== c) : [...prev, c]
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <AppChrome />

      {/* Hero — Task 6: subtle grid pattern overlay */}
      <section className="bg-gradient-to-br from-navy via-navy to-navy/90 text-white px-6 py-16 relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-[0.04] pointer-events-none"
          style={{
            backgroundImage:
              "linear-gradient(rgba(255,255,255,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.5) 1px, transparent 1px)",
            backgroundSize: "32px 32px",
          }}
        />
        <div className="max-w-6xl mx-auto relative">
          <div className="inline-flex items-center gap-2 px-3 py-1 bg-teal/15 text-teal rounded-full text-xs font-semibold uppercase tracking-wide mb-6">
            <Sparkles className="w-3.5 h-3.5" />
            Hackathon Prototype
          </div>
          <h1 className="text-5xl font-bold mb-4 leading-tight">
            Activate clinical trial sites in<br />
            <span className="text-teal">6 to 9 weeks</span>, not 6 to 9 months.
          </h1>
          <p className="text-lg text-white/80 max-w-2xl mb-8 leading-relaxed">
            Six AI agents coordinate site selection, contract negotiation, budgeting, regulatory submissions,
            and IRB approvals — under human supervision when judgment is required.
          </p>
          <div className="grid grid-cols-3 gap-6 max-w-xl">
            <HeroStat value="$250M" label="Annual revenue impact" />
            <HeroStat value="142 days" label="Saved per Phase III trial" />
            <HeroStat value="1,100+" label="Avacare sites accessible" />
          </div>
        </div>
      </section>

      {/* Agent pillars */}
      <section className="px-6 py-10 bg-white border-b">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-6">
            The Six Agents
          </h2>
          <div className="grid grid-cols-3 md:grid-cols-6 gap-4">
            <AgentPillar icon={Building2}      name="Site Selection" />
            <AgentPillar icon={ClipboardCheck} name="Feasibility" />
            <AgentPillar icon={FileText}       name="Contract" />
            <AgentPillar icon={Calculator}     name="Budget" />
            <AgentPillar icon={ShieldCheck}    name="Regulatory" />
            <AgentPillar icon={Scale}          name="IRB" />
          </div>
        </div>
      </section>

      {/* Protocol input — Task 5: teal stripe + Rocket icon tile */}
      <section className="flex-1 px-6 py-12">
        <div className="max-w-3xl mx-auto">
          <div className="bg-white rounded-2xl shadow-md border border-gray-200 overflow-hidden">
            <div className="h-1.5 bg-gradient-to-r from-teal to-navy" />

            <div className="p-8">
              <div className="flex items-start gap-3 mb-6">
                <div className="w-10 h-10 rounded-lg bg-teal/10 flex items-center justify-center flex-shrink-0">
                  <Rocket className="w-5 h-5 text-teal" strokeWidth={2} />
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase tracking-wide text-teal mb-1">
                    Get Started
                  </div>
                  <h2 className="text-2xl font-bold text-navy">Start a new activation</h2>
                  <p className="text-sm text-gray-500 mt-1">
                    Paste your protocol synopsis and confirm the target countries.
                  </p>
                </div>
              </div>

              <div className="mb-5">
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm font-semibold text-navy">Protocol Synopsis</label>
                  <button
                    onClick={loadDemo}
                    className="text-xs font-semibold text-teal hover:text-teal/80 transition-colors"
                  >
                    Load demo protocol →
                  </button>
                </div>
                <textarea
                  value={synopsis}
                  onChange={e => setSynopsis(e.target.value)}
                  rows={10}
                  placeholder="Paste protocol synopsis here…"
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg text-sm font-mono focus:outline-none focus:ring-2 focus:ring-teal/40 focus:border-teal resize-none"
                />
              </div>

              <div className="mb-6">
                <label className="text-sm font-semibold text-navy mb-2 block">Target Countries</label>
                <div className="flex flex-wrap gap-2">
                  {COUNTRIES.map(c => (
                    <motion.button
                      key={c}
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.95 }}
                      transition={{ duration: 0.15 }}
                      onClick={() => toggleCountry(c)}
                      className={`px-4 py-2 rounded-lg text-sm font-semibold border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2 ${
                        targetCountries.includes(c)
                          ? "bg-navy text-white border-navy"
                          : "bg-white text-gray-600 border-gray-300 hover:border-navy"
                      }`}
                    >
                      {c}
                    </motion.button>
                  ))}
                </div>
                {showJPTip && (
                  <div className="mt-3 text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded px-3 py-2">
                    Tip: include Japan in your target countries to see the human-in-the-loop exception flow.
                  </div>
                )}
              </div>

              {error && (
                <div className="mb-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
                  {error}
                </div>
              )}

              <motion.button
                whileHover={!synopsis.trim() || loading ? {} : { y: -1 }}
                whileTap={!synopsis.trim() || loading ? {} : { scale: 0.97 }}
                transition={{ duration: 0.15 }}
                onClick={start}
                disabled={!synopsis.trim() || targetCountries.length === 0 || loading}
                className="w-full px-6 py-3 bg-navy text-white font-bold rounded-lg hover:bg-navy/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Starting activation…
                  </>
                ) : (
                  <>
                    Start Activation
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </motion.button>
            </div>
          </div>
        </div>
      </section>

      {/* Task 7: Powered by IQVIA assets */}
      <section className="px-6 pb-8">
        <div className="max-w-3xl mx-auto">
          <div className="flex items-center gap-3 text-xs text-gray-500">
            <span className="font-semibold uppercase tracking-wide">Powered by IQVIA assets:</span>
            <div className="flex flex-wrap gap-2">
              <AssetBadge name="Avacare Network" />
              <AssetBadge name="GrantPlan" />
              <AssetBadge name="MIDAS" />
              <AssetBadge name="DIPA" />
            </div>
          </div>
        </div>
      </section>

      {/* Task 8: Recent activations */}
      <section className="px-6 pb-12">
        <div className="max-w-3xl mx-auto">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-3">
            Recent activations
          </h3>
          <div className="space-y-2">
            <RecentActivationRow
              protocol="Phase III NSCLC · PD-L1 ≥50%"
              sites={14}
              savings="$1.61M"
              date="12 days ago"
            />
            <RecentActivationRow
              protocol="Phase II HER2+ breast cancer"
              sites={9}
              savings="$890K"
              date="23 days ago"
            />
            <RecentActivationRow
              protocol="Phase III chronic kidney disease"
              sites={22}
              savings="$2.4M"
              date="6 weeks ago"
            />
          </div>
        </div>
      </section>

      {/* Task 9: What you'll get */}
      <section className="px-6 pb-16">
        <div className="max-w-3xl mx-auto">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-3">
            What you'll get
          </h3>
          <div className="grid grid-cols-3 gap-3">
            <PreviewTile
              icon={Layers}
              title="Live dashboard"
              description="6 agents working in parallel with real-time updates"
            />
            <PreviewTile
              icon={FileText}
              title="Inspectable output"
              description="Site rankings, redlined CTAs, budgets, ICFs — all drill-down"
            />
            <PreviewTile
              icon={Package}
              title="Activation package"
              description="Complete deliverables ready to ship to sponsor"
            />
          </div>
        </div>
      </section>

      <footer className="px-6 py-5 border-t bg-white text-xs text-gray-400 text-center">
        IQVIA Hackathon 2026 · Solution 1: Agentic Site Activation Accelerator · Click "Load demo protocol" to begin
      </footer>
    </div>
  )
}

function HeroStat({ value, label }: { value: string; label: string }) {
  return (
    <div>
      <div className="text-3xl font-bold text-teal mb-1">{value}</div>
      <div className="text-sm text-white/70">{label}</div>
    </div>
  )
}

function AgentPillar({ icon: Icon, name }: { icon: LucideIcon; name: string }) {
  return (
    <div className="flex flex-col items-center text-center gap-2 p-3 rounded-lg hover:bg-gray-50 transition-colors">
      <div className="w-12 h-12 rounded-xl bg-navy/5 flex items-center justify-center">
        <Icon className="w-5 h-5 text-navy" strokeWidth={2} />
      </div>
      <div className="text-xs font-semibold text-navy">{name}</div>
    </div>
  )
}

function AssetBadge({ name }: { name: string }) {
  return (
    <span className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-xs font-semibold">
      {name}
    </span>
  )
}

function RecentActivationRow({ protocol, sites, savings, date }: {
  protocol: string
  sites: number
  savings: string
  date: string
}) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 px-4 py-3 flex items-center gap-4 text-sm hover:border-teal/40 transition-colors cursor-default">
      <div className="w-8 h-8 rounded bg-teal/10 flex items-center justify-center flex-shrink-0">
        <CheckCircle2 className="w-4 h-4 text-teal" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="font-semibold text-navy truncate">{protocol}</div>
        <div className="text-xs text-gray-500 mt-0.5">{sites} sites · {date}</div>
      </div>
      <div className="text-amber-600 font-bold flex-shrink-0">{savings} saved</div>
    </div>
  )
}

function PreviewTile({ icon: Icon, title, description }: {
  icon: LucideIcon
  title: string
  description: string
}) {
  return (
    <div className="bg-gradient-to-br from-white to-gray-50 rounded-lg border border-gray-200 p-4 hover:border-teal/40 transition-colors">
      <div className="w-10 h-10 rounded-lg bg-navy/5 flex items-center justify-center mb-3">
        <Icon className="w-5 h-5 text-navy" strokeWidth={2} />
      </div>
      <div className="font-semibold text-navy text-sm mb-1">{title}</div>
      <div className="text-xs text-gray-500 leading-relaxed">{description}</div>
    </div>
  )
}
