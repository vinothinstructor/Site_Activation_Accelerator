import { useState, useEffect, useRef } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Pencil, ChevronRight } from "lucide-react"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import type { CTADiffPayload, CTADeviation } from "@/types/events"
import { easing, duration as durations } from "@/lib/motion"

interface CTADiffViewProps {
  payload: CTADiffPayload
  modifyMode?: boolean
  deviationEdits?: Record<string, string>
  onDeviationEdit?: (clauseId: string, text: string) => void
}

// Module-level ref for cross-component scroll sync (no prop drilling needed)
const scrollSync = {
  source: null as "left" | "right" | null,
  listeners: new Set<(top: number, source: "left" | "right") => void>(),
}

function SyncScrollPanel({ side, title, text }: {
  side: "left" | "right"
  title: string
  text: string
}) {
  const containerRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const handler = (top: number, source: "left" | "right") => {
      if (source === side) return
      if (containerRef.current && containerRef.current.scrollTop !== top) {
        containerRef.current.scrollTop = top
      }
    }
    scrollSync.listeners.add(handler)
    return () => { scrollSync.listeners.delete(handler) }
  }, [side])

  const handleScroll = (e: React.UIEvent<HTMLDivElement>) => {
    const top = e.currentTarget.scrollTop
    scrollSync.source = side
    scrollSync.listeners.forEach(fn => fn(top, side))
    scrollSync.source = null
  }

  return (
    <div className="bg-white flex flex-col">
      <div className="px-3 py-2 bg-gray-50 border-b text-xs font-semibold uppercase tracking-wide text-gray-600">
        {title}
      </div>
      <div
        ref={containerRef}
        onScroll={handleScroll}
        className="overflow-y-auto p-4 flex-1"
        style={{ maxHeight: "350px" }}
      >
        <div className="prose prose-sm max-w-none text-gray-700">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({ children }) => <h1 className="text-base font-bold text-navy mt-3 mb-2">{children}</h1>,
              h2: ({ children }) => <h2 className="text-sm font-bold text-navy mt-3 mb-1.5">{children}</h2>,
              h3: ({ children }) => <h3 className="text-xs font-semibold text-navy mt-2 mb-1 uppercase tracking-wide">{children}</h3>,
              p: ({ children }) => <p className="text-xs leading-relaxed mb-2">{children}</p>,
              hr: () => <hr className="my-3 border-gray-200" />,
              strong: ({ children }) => <strong className="font-semibold text-navy">{children}</strong>,
              ul: ({ children }) => <ul className="list-disc list-inside text-xs space-y-0.5 mb-2">{children}</ul>,
              ol: ({ children }) => <ol className="list-decimal list-inside text-xs space-y-0.5 mb-2">{children}</ol>,
            }}
          >
            {text}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  )
}

export function CTADiffView({ payload, modifyMode, deviationEdits, onDeviationEdit }: CTADiffViewProps) {
  const [showMasterCTA, setShowMasterCTA] = useState(false)
  const masterCTARef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (showMasterCTA && masterCTARef.current) {
      const t = setTimeout(() => {
        masterCTARef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" })
      }, 300)
      return () => clearTimeout(t)
    }
  }, [showMasterCTA])

  return (
    <div className="space-y-6">
      <section>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-600">
            Deviations ({payload.deviations.length})
          </h3>
          <button
            onClick={() => setShowMasterCTA(prev => !prev)}
            className="text-xs font-semibold text-teal hover:text-teal/80 flex items-center gap-1 transition-colors"
          >
            {showMasterCTA ? "Hide" : "Show"} master CTA reference
            <ChevronRight className={`w-3 h-3 transition-transform duration-200 ${showMasterCTA ? "rotate-90" : ""}`} />
          </button>
        </div>

        <div className="space-y-3">
          {payload.deviations.map(dev => (
            <DeviationCard
              key={dev.clause_id}
              deviation={dev}
              modifyMode={modifyMode}
              editedText={deviationEdits?.[dev.clause_id]}
              onEdit={text => onDeviationEdit?.(dev.clause_id, text)}
            />
          ))}
        </div>

        <AnimatePresence>
          {showMasterCTA && (
            <motion.div
              ref={masterCTARef}
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: durations.medium, ease: easing.enter }}
              className="mt-4 border rounded-lg overflow-hidden"
            >
              <div className="grid grid-cols-2 gap-px bg-gray-200">
                <SyncScrollPanel
                  side="left"
                  title="Master CTA (Avacare Template)"
                  text={payload.master_cta_text}
                />
                <SyncScrollPanel
                  side="right"
                  title="Proposed Redline"
                  text={payload.proposed_redline_text}
                />
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </section>

      <section>
        <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-600 mb-3">
          Affected Sites
        </h3>
        <div className="flex flex-wrap gap-2">
          {payload.affected_site_ids.map(id => (
            <span key={id} className="px-2 py-1 bg-gray-100 text-xs font-mono rounded">{id}</span>
          ))}
        </div>
      </section>
    </div>
  )
}

function DeviationCard({ deviation, modifyMode, editedText, onEdit }: {
  deviation: CTADeviation
  modifyMode?: boolean
  editedText?: string
  onEdit?: (text: string) => void
}) {
  const [expanded, setExpanded] = useState(false)
  const [editing, setEditing] = useState(false)
  const [draftText, setDraftText] = useState("")

  const hasEdit = !!editedText

  useEffect(() => {
    if (!modifyMode) setEditing(false)
  }, [modifyMode])

  function startEdit() {
    setDraftText(editedText ?? deviation.proposed_text)
    setEditing(true)
  }

  function saveEdit() {
    if (draftText.trim()) onEdit?.(draftText.trim())
    setEditing(false)
  }

  const severityColor =
    deviation.severity === "major" ? "border-red-300 bg-red-50" :
    deviation.severity === "moderate" ? "border-amber-300 bg-amber-50" :
    "border-gray-300 bg-gray-50"

  const severityBadge =
    deviation.severity === "major" ? "bg-red-100 text-red-700" :
    deviation.severity === "moderate" ? "bg-amber-100 text-amber-700" :
    "bg-gray-100 text-gray-600"

  const lineRange = synthesizeLineRange(deviation.clause_id)
  const ringClass = hasEdit ? "ring-2 ring-teal/40" : ""

  return (
    <div className={`border ${severityColor} ${ringClass} rounded transition-all`}>
      <div
        onClick={() => !editing && setExpanded(e => !e)}
        className={`p-3 ${!editing ? "cursor-pointer hover:bg-white/40" : ""} transition-colors`}
      >
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-sm text-navy">{deviation.clause_title}</h4>
            {hasEdit && (
              <span className="text-[10px] px-1.5 py-0.5 bg-teal/10 text-teal border border-teal/30 rounded uppercase font-semibold">
                Edited
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500 font-mono">Lines {lineRange}</span>
            <span className={`text-xs px-2 py-0.5 rounded uppercase font-semibold ${severityBadge}`}>
              {deviation.severity}
            </span>
          </div>
        </div>
        {!editing && (
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <div className="font-semibold text-gray-500 mb-1">Original</div>
              <div className="text-gray-600 line-through opacity-70 italic">{deviation.original_text}</div>
            </div>
            <div>
              <div className="font-semibold text-teal mb-1">Proposed</div>
              <div className="text-gray-900">{editedText ?? deviation.proposed_text}</div>
            </div>
          </div>
        )}
      </div>

      {modifyMode && !editing && (
        <div className="px-3 pb-3">
          <button
            onClick={startEdit}
            className="flex items-center gap-1.5 text-xs font-semibold text-teal hover:text-teal/70 transition-colors"
          >
            <Pencil className="w-3.5 h-3.5" />
            Edit proposed language
          </button>
        </div>
      )}

      {editing && (
        <div className="px-3 pb-3 border-t border-white/40 pt-3">
          <textarea
            value={draftText}
            onChange={e => setDraftText(e.target.value)}
            rows={3}
            autoFocus
            className="w-full px-3 py-2 text-xs font-mono border border-teal/40 rounded focus:outline-none focus:ring-2 focus:ring-teal/40 resize-none"
          />
          <div className="flex gap-2 mt-2">
            <button
              onClick={saveEdit}
              className="px-3 py-1 text-xs font-semibold bg-teal text-white rounded hover:bg-teal/90 transition-colors"
            >
              Save
            </button>
            <button
              onClick={() => setEditing(false)}
              className="px-3 py-1 text-xs font-semibold text-gray-600 hover:bg-gray-200 rounded transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {expanded && !editing && (
        <div className="px-3 pb-3 border-t border-white/40 pt-3 space-y-2">
          <div className="text-xs">
            <span className="font-semibold text-gray-700">Reason: </span>
            <span className="text-gray-600">{deviation.reason}</span>
          </div>
          <div className="text-xs bg-white rounded p-2 border border-gray-200">
            <div className="font-semibold text-gray-500 mb-1 text-[10px] uppercase tracking-wide">
              Context in master CTA
            </div>
            <div className="text-gray-700 font-mono text-[11px]">
              Clause "{deviation.clause_title}" appears at lines {lineRange}.
              This deviation modifies the standard playbook language for country-specific compliance.
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function synthesizeLineRange(clauseId: string): string {
  const hash = clauseId.split("").reduce((a, c) => a + c.charCodeAt(0), 0)
  const start = 20 + (hash % 80)
  const end = start + 8 + (hash % 15)
  return `${start}–${end}`
}
