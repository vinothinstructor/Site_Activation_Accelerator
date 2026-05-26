import { motion, AnimatePresence } from "framer-motion"
import type { ReactNode } from "react"
import { X } from "lucide-react"
import { easing, duration as durations } from "@/lib/motion"
import { useReducedMotion } from "@/hooks/useReducedMotion"

interface DrawerProps {
  open: boolean
  onClose: () => void
  title: ReactNode
  subtitle?: ReactNode
  headerEyebrow?: string
  width?: string
  children: ReactNode
  footer?: ReactNode
  headerVariant?: "navy" | "teal" | "amber"
}

export function Drawer({
  open, onClose, title, subtitle, headerEyebrow,
  width = "w-[800px]",
  children, footer,
  headerVariant = "navy",
}: DrawerProps) {
  const reducedMotion = useReducedMotion()

  const headerBg = {
    navy: "bg-navy",
    teal: "bg-teal",
    amber: "bg-amber-500",
  }[headerVariant]

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: reducedMotion ? 0 : durations.short }}
            className="fixed inset-0 bg-black/30 z-40"
            onClick={onClose}
          />
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ duration: reducedMotion ? 0 : durations.medium, ease: easing.enter }}
            className={`fixed top-0 right-0 h-full ${width} max-w-full bg-white z-50 shadow-2xl flex flex-col`}
          >
            <header className={`px-6 py-4 border-b ${headerBg} text-white flex-shrink-0`}>
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  {headerEyebrow && (
                    <div className="text-xs uppercase tracking-wide text-white/70 mb-1">
                      {headerEyebrow}
                    </div>
                  )}
                  <h2 className="text-lg font-bold leading-snug">{title}</h2>
                  {subtitle && (
                    <div className="mt-1 text-sm text-white/80 leading-relaxed">{subtitle}</div>
                  )}
                </div>
                <button
                  onClick={onClose}
                  className="text-white/70 hover:text-white p-1 -mt-1 flex-shrink-0 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-1"
                  aria-label="Close"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </header>

            <div className="flex-1 overflow-auto p-6">
              {children}
            </div>

            {footer && (
              <footer className="px-6 py-4 border-t bg-gray-50 flex-shrink-0">
                {footer}
              </footer>
            )}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}
