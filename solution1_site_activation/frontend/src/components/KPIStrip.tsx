import { motion, useMotionValue, useTransform, animate } from "framer-motion"
import { useEffect, useState } from "react"
import { useActivationStore } from "@/store/activationStore"
import { duration as durations, easing } from "@/lib/motion"
import { useReducedMotion } from "@/hooks/useReducedMotion"
import { InfoIcon } from "@/components/InfoIcon"

function AnimatedNumber({
  value,
  formatter = (n: number) => Math.round(n).toLocaleString(),
}: {
  value: number
  formatter?: (n: number) => string
}) {
  const reducedMotion = useReducedMotion()
  const motionValue = useMotionValue(0)
  const rounded = useTransform(motionValue, formatter)
  const [pulse, setPulse] = useState(false)

  useEffect(() => {
    if (reducedMotion) {
      motionValue.set(value)
      return
    }
    const controls = animate(motionValue, value, {
      duration: durations.long,
      ease: easing.standard,
    })
    setPulse(true)
    const t = setTimeout(() => setPulse(false), 600)
    return () => {
      controls.stop()
      clearTimeout(t)
    }
  }, [value, motionValue, reducedMotion])

  return (
    <motion.span
      animate={{ scale: pulse ? [1, 1.04, 1] : 1 }}
      transition={{ duration: 0.4, ease: easing.emphasis }}
      style={{ display: "inline-block" }}
    >
      <motion.span>{rounded}</motion.span>
    </motion.span>
  )
}

function Cell({
  label,
  value,
  suffix,
  valueSuffix,
  highlight = false,
  flagged = false,
  formatter,
  infoId,
}: {
  label: string
  value: number
  suffix: string
  valueSuffix?: string
  highlight?: boolean
  flagged?: boolean
  formatter?: (n: number) => string
  infoId?: string
}) {
  return (
    <div className="px-5 py-4 border-r last:border-r-0">
      <div className="flex items-center gap-1 text-xs uppercase tracking-wide text-gray-500 mb-1">
        {label}
        {infoId && <InfoIcon id={infoId} />}
      </div>
      <div className={`text-3xl font-bold ${
        flagged ? "text-status-blocked" : highlight ? "text-amber-500" : "text-navy"
      }`}>
        <AnimatedNumber value={value} formatter={formatter} />
        {valueSuffix && <span>{valueSuffix}</span>}
      </div>
      <div className="text-xs text-gray-400 mt-1">{suffix}</div>
    </div>
  )
}

export function KPIStrip() {
  const kpis = useActivationStore(s => s.kpis)
  const pendingExceptionsCount = useActivationStore(
    s => s.exceptions.filter(e => e.status === "pending").length
  )
  const siteSelection = useActivationStore(s => s.siteSelection) as { ranked_sites?: unknown[] } | null

  const siteCount = siteSelection?.ranked_sites?.length ?? 0
  const completionPct = kpis?.completion_pct ?? 0
  const dayOfTrial = completionPct ? Math.round(completionPct * 56 / 100) : 0
  const costSaved = kpis?.cost_saved_usd ?? 0

  return (
    <div className="bg-white border-b grid grid-cols-5 shadow-sm">
      <Cell label="Sites" value={siteCount || 14} suffix="targeted" />
      <Cell label="Day" value={dayOfTrial} suffix="of 56" infoId="kpi-day" />
      <Cell label="Activation" value={completionPct} valueSuffix="%" suffix="complete" highlight infoId="kpi-activation" />
      <Cell
        label="Cost Saved"
        value={costSaved}
        formatter={(n) => `$${(n / 1_000_000).toFixed(2)}M`}
        suffix="vs CRO baseline"
        highlight
        infoId="kpi-cost-saved"
      />
      <Cell
        label="Exceptions"
        value={pendingExceptionsCount}
        suffix="pending"
        flagged={pendingExceptionsCount > 0}
      />
    </div>
  )
}
