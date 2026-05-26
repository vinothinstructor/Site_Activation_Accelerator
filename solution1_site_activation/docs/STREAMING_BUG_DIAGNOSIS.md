# Streaming Render Bug — Diagnosis

**Date:** 2026-05-25
**Status:** RESOLVED. Root cause confirmed from console output. Fix applied.

---

## What we know from code inspection

### 1. `thoughtsStore.ts` — current state of `append()`

`flushSync` IS imported from `react-dom` and IS called inside `append()`. The try-catch IS present. There is no conditional that skips flushSync.

```typescript
append(agent: AgentName, chunk: string): void {
  // ... buffer update ...
  const listeners = this.listeners.get(agent)
  if (!listeners || listeners.size === 0) return  // ← early exit if no subscribers

  try {
    flushSync(() => {
      listeners.forEach(fn => fn())
    })
  } catch (e) {
    // falls back to direct notify (no flush)
    listeners.forEach(fn => fn())
  }
}
```

**Concern A:** If `flushSync` consistently throws, the `catch` block fires `listeners.forEach(fn => fn())` — a direct, un-flushed notification. React 18 automatic batching may still batch these notifications with other pending renders in the same task, making chunks appear all at once.

**Concern B:** If `listeners.size === 0` when chunks arrive, the buffer accumulates silently. This could happen during a brief window at agent startup before `AgentRow` has subscribed.

### 2. `wsHandler.ts` — `agent_thought_chunk` handling

```typescript
if (event.type === "agent_thought_chunk") {
  thoughtsStore.append(event.agent, event.chunk)
  return
}
```

- No scheduling primitives (no setTimeout, queueMicrotask, rAF).
- No version gap check — `agent_thought_chunk` is an `AmbientEvent` with no `version` field, so the gap-check guard at the top of `handleWsEvent` never intercepts it.
- `append` is called synchronously per chunk. ✓

### 3. `AgentRow.tsx` — thought rendering

```typescript
const thought = useAgentThought(agent)  // useSyncExternalStore
// ...
const showThought = (isActive || hasRecentlyCompleted) && thought.length > 0
// ...
{showThought && (
  <motion.div key="thought" ...>
    {thought}
    {status.state === "running" && <span ... />}
  </motion.div>
)}
```

- `thought` is read directly from `useSyncExternalStore` — no `useMemo`, no `useDeferredValue`, no intermediate state.
- No `React.memo` wrapping observed on `AgentRow` or `AgentGrid`.
- Rendered as `{thought}` — no transformation.

**Concern C — `useDelayedRunningToDone`:** The component reads `status` from `displayStatus = useDelayedRunningToDone(rawStatus, 2000)`. This hook uses an internal `useState` + `useEffect`. On agent startup:
1. `rawStatus` changes to `{ state: "running" }` via Zustand
2. `AgentRow` re-renders — but `useDelayedRunningToDone`'s `displayed` state hasn't been updated yet (the `useEffect` is async)
3. `displayStatus` may briefly reflect the old state (null or queued)
4. `isActive = false` during this brief window
5. `showThought = false` — chunks that arrive during this window are buffered silently
6. `useEffect` fires, `setDisplayed(running_status)` → re-render → `isActive = true`
7. Panel becomes visible with whatever text has accumulated

If **all** chunks for a short intro stream (budget intro: ~3 chunks at 333ms = 1 second total) arrive within the window between steps 2-6, they'd all appear at once when the panel becomes visible. However, the 333ms first-chunk delay makes this unlikely — the effect should have fired long before the first chunk arrives.

**Concern D — framer-motion `height: "auto" animation`:** The `motion.div` animates `height: 0 → auto` on entry (0.3s). As text grows with each chunk, framer-motion re-measures and re-animates the height. This could visually obscure the word-by-word growth, making it look like text "appears" rather than "streams".

### 4. App initialization — potential flushSync interaction

`main.tsx` uses `StrictMode` + `createRoot`. In React 18's StrictMode + concurrent mode, `flushSync` has documented restrictions:
- Throws if called during a React render
- Throws if called inside a `useTransition` or `startTransition`
- Throws during concurrent render teardown

The WebSocket `onmessage` fires as a native browser macrotask, NOT during a React render. `flushSync` should work correctly here. **However**, if another WS event (e.g., `agent_status_changed`) triggers a Zustand update that React is in the middle of processing when the thought chunk arrives, `flushSync` could throw.

This timing is tight but plausible: the backend sends `agent_status_changed` and `agent_thought_chunk` events very close together. If the browser delivers both as separate macrotasks in rapid succession, and React hasn't finished committing the first update when the second macrotask fires, `flushSync` in the second handler could throw.

---

## Hypotheses ranked by likelihood

| # | Hypothesis | Likelihood | Why |
|---|---|---|---|
| B | `flushSync` throws on every call; fallback to un-flushed notify; React batches | **High** | StrictMode + rapid successive WS events; fallback path is silent |
| D | `framer-motion` height animation visually obscures word-by-word growth | **Medium** | Height re-animation on each content update; may look like "all at once" |
| C | `isActive = false` briefly at startup; first N chunks silently buffered | **Low-medium** | 333ms delay before first chunk gives effect time to fire |
| A | No listeners when chunks arrive | **Low** | `AgentRow` is always mounted during activation |

---

## Console output analysis (confirmed)

User ran a fresh activation and pasted ~300 lines of console output. Key findings:

- `flushSync completed successfully` logged after **every single chunk** — flushSync never threw
- `[AgentRow render]` logs showed `thoughtLen` growing with each chunk (e.g., 74 → 154 → 231...)
- React IS re-rendering per chunk and the DOM IS being updated

This eliminated hypotheses A, B, and C. React rendering was working correctly throughout.

---

## Confirmed root cause — Hypothesis D

**framer-motion `height: "auto"` animation clips streaming text.**

The thought panel used:
```tsx
initial={{ opacity: 0, height: 0 }}
animate={{ opacity: 1, height: "auto" }}
exit={{ opacity: 0, height: 0 }}
```

framer-motion internally sets `overflow: hidden` during height transitions to measure and animate the height. Each new chunk added text, increasing the element's natural height, which triggered a new height animation. During each re-animation, the new text was clipped by `overflow: hidden` until the animation settled. At stream end, all animations completed and the full text became visible simultaneously — giving the "all at once" appearance even though the DOM was being updated correctly throughout.

---

## Fix applied

Changed `motion.div` in `AgentRow.tsx` to opacity-only animation:
```tsx
initial={{ opacity: 0 }}
animate={{ opacity: 1 }}
exit={{ opacity: 0 }}
```

No height animation → no `overflow: hidden` → streaming text visible as each chunk arrives.

All diagnostic console.log statements removed from `thoughtsStore.ts`, `wsHandler.ts`, and `AgentRow.tsx`.
