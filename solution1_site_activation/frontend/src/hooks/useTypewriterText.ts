import { useEffect, useRef, useState } from "react"
import { useAgentThought, thoughtsStore } from "@/store/thoughtsStore"
import type { AgentName } from "@/types/events"

const WORD_REVEAL_INTERVAL_MS = 33

/**
 * Returns a typewriter view of an agent's streaming thought.
 *
 * The full text accumulates in thoughtsStore as WebSocket chunks arrive.
 * This hook reveals it word-by-word via setInterval, independent of chunk
 * arrival timing — so the typing effect is guaranteed even if React batches
 * all chunk renders into a single commit.
 */
export function useTypewriterText(agent: AgentName): {
  text: string
  isTyping: boolean
} {
  const fullText = useAgentThought(agent)
  const [revealedLength, setRevealedLength] = useState(0)
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  // Reset if buffer shrinks (new activation started)
  useEffect(() => {
    if (fullText.length < revealedLength) {
      setRevealedLength(fullText.length)
    }
  }, [fullText.length, revealedLength])

  // Start/stop the typewriter interval
  useEffect(() => {
    if (revealedLength >= fullText.length) {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
      return
    }

    if (intervalRef.current) return // already running

    intervalRef.current = setInterval(() => {
      setRevealedLength(prev => {
        const current = thoughtsStore.get(agent)
        if (prev >= current.length) {
          if (intervalRef.current) {
            clearInterval(intervalRef.current)
            intervalRef.current = null
          }
          return prev
        }
        return findNextWordBoundary(current, prev)
      })
    }, WORD_REVEAL_INTERVAL_MS)

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
    }
  }, [agent, fullText.length, revealedLength])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
    }
  }, [])

  return {
    text: fullText.slice(0, revealedLength),
    isTyping: revealedLength < fullText.length,
  }
}

function findNextWordBoundary(text: string, from: number): number {
  if (from >= text.length) return text.length
  let i = from
  while (i < text.length && /\s/.test(text[i])) i++
  while (i < text.length && !/\s/.test(text[i])) i++
  if (i < text.length && /\s/.test(text[i])) i++
  return i
}
