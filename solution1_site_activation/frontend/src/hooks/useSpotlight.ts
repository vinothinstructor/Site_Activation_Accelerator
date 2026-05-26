import { useEffect, useState } from "react"
import { useActivationStore } from "@/store/activationStore"

export function useSpotlightActive(): boolean {
  const endsAt = useActivationStore(s => s.spotlightEndsAt)
  const [active, setActive] = useState(false)

  useEffect(() => {
    if (!endsAt) {
      setActive(false)
      return
    }
    const now = Date.now()
    if (now >= endsAt) {
      setActive(false)
      return
    }
    setActive(true)
    const t = setTimeout(() => setActive(false), endsAt - now)
    return () => clearTimeout(t)
  }, [endsAt])

  return active
}
