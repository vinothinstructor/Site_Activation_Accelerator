import { motion, AnimatePresence } from "framer-motion"
import { useActivationStore } from "@/store/activationStore"
import { useSpotlightActive } from "@/hooks/useSpotlight"
import { duration, easing } from "@/lib/motion"
import type { ExceptionRecord } from "@/types/events"

export function ExceptionQueue() {
  const allExceptions = useActivationStore(s => s.exceptions)
  const openException = useActivationStore(s => s.openException)
  const exceptions = allExceptions.filter(e => e.status === "pending")
  const spotlightActive = useSpotlightActive()

  return (
    <div className={`bg-white rounded-lg shadow-sm border transition-all duration-700 ${
      spotlightActive ? "ring-4 ring-teal/40 shadow-lg" : ""
    }`}>
      <div className="px-4 py-3 border-b bg-gray-50 flex items-center gap-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-gray-600">
          Exception Queue
        </span>
        {exceptions.length > 0 && (
          <span className="ml-1 px-2 py-0.5 text-xs font-semibold rounded-full bg-red-100 text-red-700">
            {exceptions.length}
          </span>
        )}
      </div>
      <div className="p-3 space-y-2 min-h-[200px]">
        <AnimatePresence>
          {exceptions.length === 0 ? (
            <div className="text-sm text-gray-400 text-center py-8">No exceptions pending</div>
          ) : (
            exceptions.map(exc => (
              <ExceptionCard
                key={exc.exception_id}
                exception={exc}
                onClick={() => openException(exc.exception_id)}
              />
            ))
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}

function ExceptionCard({ exception, onClick }: { exception: ExceptionRecord; onClick: () => void }) {
  const severityBorder =
    exception.severity === "blocked" ? "border-l-red-500 bg-red-50" :
    exception.severity === "warn" ? "border-l-amber-500 bg-amber-50" :
    "border-l-blue-500 bg-blue-50"

  return (
    <motion.button
      layoutId={`exception-card-${exception.exception_id}`}
      layout
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 20 }}
      transition={{
        layout: { duration: duration.medium, ease: easing.enter },
        opacity: { duration: duration.short },
      }}
      onClick={onClick}
      className={`w-full text-left p-3 border-l-4 ${severityBorder} rounded-r hover:shadow-md transition-shadow`}
    >
      <div className="flex items-start justify-between gap-2 mb-1">
        <span className="text-xs font-semibold uppercase text-red-700">{exception.severity}</span>
        <span className="text-xs text-gray-400">
          {new Date(exception.raised_at).toLocaleTimeString()}
        </span>
      </div>
      <span className="block font-semibold text-sm text-navy mb-1 line-clamp-2">
        {exception.title}
      </span>
      <span className="block text-xs text-gray-600 line-clamp-2">
        {exception.description}
      </span>
      <div className="text-xs text-teal mt-2 font-semibold">Click to review →</div>
    </motion.button>
  )
}
