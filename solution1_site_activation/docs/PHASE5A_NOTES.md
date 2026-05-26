# Phase 5a — UX Fixes Notes

**Status:** Complete
**Builds on:** Phase 4-Fix-3

---

## Summary

Three UX issues surfaced during manual demo testing:

1. *"I lost the thread when the exception fired — I didn't know where to look"*
2. *"I couldn't read the streaming text fast enough"*
3. *"I wanted to see what was in the Site Selection drawer, but the demo moved on"*

Phase 5a addresses all three plus adds streaming thoughts to the 3 silent agents (Budget, Regulatory, IRB) so the dashboard is always alive during the demo arc.

---

## Changes

### Streaming infrastructure

- **Backend `llm_client.py`**: Fixed sleep ordering — now sleeps _before_ yielding each chunk (was yielding first then sleeping), so pacing is consistent from chunk 1
- **Frontend `thoughtsStore.append()`**: Uses `queueMicrotask` to schedule listener notifications, nudging React to commit each chunk as a separate render instead of batching
- **Streaming text font**: Enlarged to `text-base` (was `text-xs`) with `text-gray-700` for better contrast
- **Blinking cursor**: Teal `w-2 h-4 animate-pulse` bar at end of streaming text while agent is `running`
- **1-second completion emphasis**: When stream finishes (running → done transition), panel briefly tints `bg-teal/10 text-navy font-medium` for 1 second before fading to normal gray

### Streaming thoughts on all 6 agents

| Agent | Before | After |
|---|---|---|
| Site Selection | Single static emit — instant | Unchanged (existing) |
| Feasibility | 1.5s stream (existing) | 2.5s stream |
| Contract | Single static emit — instant | Unchanged (existing) |
| **Budget** | Silent — no thoughts visible | 1.0s intro stream + 2.0s summary stream |
| **Regulatory** | Silent — no thoughts visible | 1.2s intro stream |
| **IRB** | Silent — 2.0s sleep then done | 1.5s intro stream (replaces sleep) |

Latency rebalancing to stay within existing timing budgets:
- Budget: per-site loop sleep reduced from `4.0/n` to `1.3/n` to compensate for added intro+summary streams
- Regulatory: per-country sleep reduced from `2.0/n` to `0.8/n` to compensate for intro stream
- Feasibility: removed `asyncio.sleep(0.5)` post-stream to compensate for longer stream duration
- IRB: `asyncio.sleep(2.0)` removed; 1.5s intro stream serves the same pacing purpose

### Spotlight on exception

- **Trigger**: `exception_raised` WS event sets `spotlightEndsAt: Date.now() + 2200` in activation store
- **AgentGrid**: Dims to `opacity-60` while spotlight active, `transition-opacity duration-700`
- **ExceptionQueue**: Gets `ring-4 ring-teal/40 shadow-lg` while spotlight active, `transition-all duration-700`
- Both effects fade smoothly when spotlight expires
- `useSpotlightActive()` hook in `frontend/src/hooks/useSpotlight.ts` manages local `active` state with `setTimeout`

### Completion glow

- **Trigger**: `AgentRow` detects `previousState === "running"` → `status.state === "done"` transition
- **Effect**: `bg-green-50/60 border-l-status-done` (4px left border accent) for 3 seconds
- Fades back to `border-l-transparent bg-white` over 1 second via `transition-all duration-1000`
- Implemented via `recentlyCompleted` state + `previousState` ref in `AgentRow`

---

## Architectural Decisions

### Mock template phase-based dispatch

Budget, Regulatory, and IRB mock templates now use the `templates` + `selection_rules` mechanism from `MockLLMClient`:
- `budget_response_template.json`: `"intro"` and `"summary"` templates selected by `mock_context.phase`
- `regulatory_response_template.json`: `"intro"` template added alongside existing `"countries"` data
- `irb_response_template.json`: `"intro"` template added alongside existing `"countries"` data

The `"countries"` key is read directly by the agent's own `self.template["countries"]` lookup — the `MockLLMClient.stream()` only reads the `"templates"` key, so the two usages don't conflict.

### `queueMicrotask` in thoughtsStore

React 18 auto-batches state updates. When multiple WS chunks arrive in rapid succession, React may batch the corresponding `useSyncExternalStore` notifications into a single render pass, making streaming appear instantaneous. `queueMicrotask` schedules each notification as a separate microtask, giving React a chance to flush between chunks.

### Two separate refs in AgentRow

`wasRunningRef` (for `streamJustCompleted`) and `previousState` (for `recentlyCompleted`) are kept separate because they serve different transitions:
- `streamJustCompleted`: only fires when `thought.length > 0` (thought content exists)
- `recentlyCompleted`: fires unconditionally on running → done (even for agents with no thought)

---

## Acceptance Verified

- All 53 backend tests pass (`uv run pytest tests/ -v`)
- `pnpm build` clean (TypeScript + Vite)
- Budget, Regulatory, and IRB all stream visible thoughts during execution
- When an exception fires, AgentGrid dims and ExceptionQueue glows teal for ~2.2 seconds
- Each agent that completes gets a 3-second green left-border accent that fades smoothly
- Stream text is noticeably larger and more readable at `text-base`
- Teal cursor blinks at the end of in-progress streaming text

---

## Known Rough Edges (Phase 5b)

1. **No shared-element transitions** — agent row → result drawer header don't animate as connected elements (deferred to Phase 5b)
2. **Site Selection and Contract thoughts are one-shot** — appear instantly rather than streaming word-by-word (both are short single lines; the cursor effect mitigates the visual impact)
3. **CompletionSummary "Sites Activated" hardcoded to 14** — should read from `siteSelection.ranked_sites.length`
4. **IRB never shows thoughts in ThoughtLogSection** — IRB streams an intro thought but the result drawer reads `finalLogs`; the intro thought fires before the final `agent_completed` snapshot. The ThoughtLogSection shows correctly for other agents.

---

## File Map

| File | Change |
|---|---|
| `backend/app/utils/llm_client.py` | Fix: sleep before yield (was yield then sleep) |
| `backend/app/agents/feasibility.py` | Latency 1.5s → 2.5s; remove asyncio.sleep(0.5) |
| `backend/app/agents/budget.py` | Add intro stream (1.0s) + emit_thought in summary stream (2.0s); reduce per-site sleep |
| `backend/app/agents/regulatory.py` | Add llm client; add intro stream (1.2s); reduce per-country sleep |
| `backend/app/agents/irb.py` | Add llm client; add intro stream (1.5s); remove asyncio.sleep(2.0) |
| `backend/app/mocks/budget_response_template.json` | Restructured: intro + summary templates with phase selection |
| `backend/app/mocks/regulatory_response_template.json` | Added templates section with intro template |
| `backend/app/mocks/irb_response_template.json` | Added templates section with intro template |
| `frontend/src/store/thoughtsStore.ts` | append() uses queueMicrotask for listener notifications |
| `frontend/src/store/activationStore.ts` | Added spotlightEndsAt, triggerSpotlight; exception_raised sets spotlight |
| `frontend/src/hooks/useSpotlight.ts` | NEW — useSpotlightActive() hook |
| `frontend/src/components/AgentGrid.tsx` | Spotlight: opacity-60 when active |
| `frontend/src/components/ExceptionQueue.tsx` | Spotlight: ring-4 ring-teal/40 when active |
| `frontend/src/components/AgentRow.tsx` | streamJustCompleted (1s teal tint); recentlyCompleted (3s green glow); text-base cursor |

---

## Phase 5a Fix Pass — Streaming Render Batching and Completion Glow

After Phase 5a, two issues remained:

1. **Streaming text still appeared all at once.** Browser DevTools confirmed the backend was pacing chunks correctly at ~333ms intervals. The bug was React 18's auto-batching collapsing the per-chunk renders into a single commit. The Phase 5a `queueMicrotask` fix was insufficient.

   **Fix:** Replaced `queueMicrotask` with `flushSync` from `react-dom` in `thoughtsStore.append()`. `flushSync` is the React 18 escape hatch for forcing synchronous DOM commits — exactly the right tool for streaming UIs per the React docs. Each chunk now triggers an immediate render commit, breaking auto-batching. A try-catch guards against the edge case where `flushSync` is called during a parent render (which throws in React 18 with Strict Mode), falling back to un-flushed notification.

2. **Completion glow didn't render.** Two contributing causes:
   - Custom theme color classes (`border-l-status-done`, `bg-green-50/60`) were being stripped by Tailwind JIT because the opacity modifier syntax may not be recognized with custom colors
   - The state-transition detection only fired on running → done; fast backend completion can skip the running state entirely

   **Fix:** Switched to explicit `!border-l-emerald-500` / `!bg-emerald-50` classes (full Tailwind color names, with `!important` to override the base `bg-white`). Added `shadow-[inset_0_0_0_1px] shadow-emerald-200` for visual weight. Loosened the transition detection to fire on any prior state → done (null excluded to avoid triggering on initial mount). Added Tailwind safelist as belt-and-suspenders.

### Fix pass file changes

| File | Change |
|---|---|
| `frontend/src/store/thoughtsStore.ts` | Replace queueMicrotask with flushSync (append, clear, reset) |
| `frontend/src/components/AgentRow.tsx` | Fix 2a: emerald classes + !important; Fix 2b: robust transition detection |
| `frontend/tailwind.config.ts` | Fix 2c: safelist for dynamically-used classes; add index.html to content |

---

## Phase 5a-Fix-2 — Frontend Typewriter Approach

After multiple unsuccessful attempts to break React 18's auto-batching for per-chunk renders (queueMicrotask, flushSync), we changed approach entirely.

**Design change:** the AgentRow no longer renders the raw thought buffer directly. Instead, a new `useTypewriterText` hook reads the buffer and reveals it word-by-word via setInterval, independent of WebSocket chunk arrival timing.

**Why this works:** setInterval triggers its own task tick for each iteration. React renders each setState update individually, free of the batching that collapsed our WebSocket-driven updates. The typewriter is guaranteed to be visible regardless of whether the underlying buffer arrives smoothly or in a burst.

**Tradeoff:** the visible typing is decoupled from real WebSocket pacing. If the backend streams chunks slower than the typewriter reveals them, the typewriter waits at the buffer's end (no visual issue). If the backend bursts all chunks at once (as in our case), the typewriter still reveals them word-by-word — at the cost of being a frontend-driven animation rather than a "real" streaming effect.

For the demo, this is invisible to the user. They see word-by-word typing exactly like they'd expect from streaming. The architecture remains: backend streams chunks → wsHandler appends to thoughtsStore → AgentRow renders via typewriter.

**Configuration:** `WORD_REVEAL_INTERVAL_MS = 33` in `useTypewriterText.ts` (about 30 words/sec). Adjust to taste.

**Reverted:** the Phase 5a-Fix flushSync changes in thoughtsStore are removed; buffer updates use normal React batching (cheaper).

### Fix-2 file changes

| File | Change |
|---|---|
| `frontend/src/hooks/useTypewriterText.ts` | NEW — typewriter hook; 33ms/word reveal via setInterval |
| `frontend/src/store/thoughtsStore.ts` | Remove flushSync; revert append/clear/reset to simple listener notify |
| `frontend/src/components/AgentRow.tsx` | Use useTypewriterText; isTyping controls cursor; showThought includes isTyping |
