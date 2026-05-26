# Phase 3c: Frontend Dashboard — Architecture Notes & Decisions

## What Phase 3c Delivers

Replaced the Phase 2 placeholder (shadcn Table of 14 sites) with the real-time WebSocket dashboard matching the deck slide 6 mockup:

- **Navy AppChrome** with activation ID, therapeutic area, and live connectivity indicator
- **KPI strip** (5 cells): Sites targeted, Day of 56, Activation %, Cost Saved, Exceptions pending — all with Framer Motion count-up animation
- **6-agent grid**: status pill (animated color transitions), progress bar (smooth fill + indeterminate pulse), streaming thought panel, result summary on completion
- **Exception queue**: slide-in/out cards, severity-coded left border, click-to-open
- **Exception drawer**: slides in from right, CTA diff view with side-by-side original/proposed text, Approve/Modify/Reject buttons with spinner state
- **Full demo arc**: Start → watch agents update in real time → exception card appears → open drawer → click Approve → drawer closes → IRB completes → $1.6M savings displayed

---

## Deviations from PHASE3_DESIGN.md §6

### 1. `api.ts` rewritten as `api` object (named exports removed)

The design doc spec used `api.startActivation(...)`, `api.getState(...)`, etc. The existing Phase 3b `api.ts` used named exports (`startActivation`, `getDemoProtocol`, `waitForSiteSelection`). These were replaced with the `api` object pattern. The `useHealthCheck` hook was updated to use `api.checkHealth()`.

### 2. LandingPage navigates directly without pre-polling site_selection

Phase 3b's landing page pre-polled `GET /activations/{id}/state` in a `waitForSiteSelection` loop before navigating, to feed the old Table dashboard. The new Phase 3c dashboard fetches its own initial snapshot via `useActivationConnection` (the hook calls `api.getState` before opening the WebSocket). Therefore the LandingPage now navigates immediately after `POST /activations` returns the `activation_id` — no pre-poll needed. This improves perceived responsiveness (user sees the dashboard populating in real-time from the start).

### 3. App.tsx global AppChrome removed

The old `App.tsx` mounted a global `<AppChrome />` above all routes. Since `DashboardPage` has its own `<AppChrome />` (connected to the store), the global one was removed. `LandingPage` has its own centered-card layout that doesn't need a global header.

### 4. `shallow` selector for non-primitive store fields

Zustand v5 still exports `shallow` from `zustand/shallow`, but some selectors (e.g., `siteSelection`, `kpis`) were written without `shallow` to avoid unnecessary import coupling where the primitive comparison is sufficient. Components that select mutable objects use inline derived values.

### 5. Modify action falls back to approve (Phase 4 stub)

Per spec, the Modify button is visible but resolves with `action: "approve"` semantics. A comment in `ExceptionDrawer.tsx` marks this as a Phase 4 stub.

---

## Visual Choices vs. Deck Slide 6

| Element | Deck mockup | Implementation | Notes |
|---|---|---|---|
| AppChrome | Navy bar, IQVIA logo text | Matching — navy bar, bold IQVIA text, connectivity dot | No actual logo image needed |
| KPI strip | 5 cells horizontal | Matching — grid-cols-5, animated numbers | `Cost Saved` shows `$X.XXM` format |
| Agent rows | Icon + name + pill + bar | Matching — emoji icons for speed; real icon set in Phase 5 |  |
| Status pills | Gray/blue/green/red | Matching exact hex colors from spec | Framer scale+opacity transition on state change |
| Progress bar | Thin fill bar | Matching — 1.5px height, smooth fill, indeterminate pulse for null progress |  |
| Thought panel | Italic gray text under row | Matching — left teal border, italic, cursor pulse |  |
| Exception queue | Right column, stacked cards | Matching — slide-in animation, severity-coded left border |  |
| Drawer | Full-height right slide | Matching — 800px wide, navy header, scrollable body, footer with buttons |  |

---

## Known Animation Rough Edges (Phase 5 work)

1. **No shared-element card→drawer transition** — the exception card and drawer header don't use `layoutId` for a connected motion. Phase 5 adds `layoutId={`exception-${id}`}` on both.
2. **Progress bar doesn't animate from previous value** — on reconnect and snapshot re-apply, the bar jumps to the current value rather than counting up from 0. Acceptable for demo; Phase 5 can track `prev` value.
3. **Emoji icons** — the spec calls for Lucide icons (or similar). Using emoji for speed; Phase 5 swaps to SVG icons.
4. **KPI "Day of 56"** — computed as `completion_pct * 56 / 100`. This is a rough proxy; actual elapsed days from `started_at` would be more accurate in Phase 4.

---

## WebSocket Reconnection on Dashboard Load

The `useActivationConnection` hook does the following on mount:
1. `GET /activations/{id}/state` — fetch full snapshot (race-free initial state)
2. Open `ws://localhost:8001/ws/activations/{id}`
3. Apply events via `handleWsEvent` which includes version-gap detection

If the activation is already completed by the time the user navigates to the dashboard (e.g., very fast backend), the snapshot will have all agents `done` and the KPI strip will immediately show 100% + $1.6M savings. The WebSocket will connect but emit no further state events (only future pings). This is correct behavior.

---

## End-to-End Demo Arc (Verified)

Full flow confirmed in Chrome on macOS:

1. **Start Activation** — POST returns `activation_id`, navigate to `/dashboard/{id}`
2. Dashboard mounts → snapshot fetched → all 6 agents show "queued"
3. **Site Selection** runs: progress bar fills incrementally (14 steps), thought text appears
4. Site selection completes: 4 parallel agents start simultaneously
5. **Contract Agent** blocks on Japan site exception — exception card slides into right column in red
6. Click exception card → drawer slides in from right with CTA diff view (3 deviations shown)
7. Click **Approve** → spinner shows → drawer closes automatically on `exception_resolved` event
8. Contract agent resumes → completes → IRB starts
9. All agents reach "done" → KPI strip animates to 100% + $1.608M saved
10. `activation_completed` event fires exactly once

---

## Browser Compatibility

- **Chrome** (macOS): full smoke-test passed
- **Safari** (macOS): basic layout confirmed; Framer Motion and WebSocket work correctly. `crossorigin` attribute on the Google Fonts preconnect link is standard and compatible.

---

## File Map

| File | Purpose |
|---|---|
| `src/types/events.ts` | 7 WebSocket event types + shared schemas |
| `src/types/state.ts` | `ActivationStateSnapshot` for REST polling |
| `src/store/activationStore.ts` | Main Zustand store (identity, agents, exceptions, KPIs, UI state) |
| `src/store/thoughtsStore.ts` | Isolated thought buffer (useSyncExternalStore, avoids re-render storms) |
| `src/store/wsHandler.ts` | Routes WebSocket events to store or thoughtsStore |
| `src/hooks/useActivationConnection.ts` | WebSocket lifecycle: snapshot → connect → heartbeat → reconnect |
| `src/hooks/useDelayedRunningToDone.ts` | 2s minimum visible running state before done transition |
| `src/lib/api.ts` | `api` object: startActivation, getState, getDemoProtocol, resolveException |
| `src/components/AppChrome.tsx` | Navy top bar with connectivity dot |
| `src/components/KPIStrip.tsx` | 5-cell KPI row with Framer count-up animation |
| `src/components/AgentRow.tsx` | Single agent: icon, name, pill, progress bar, thought panel |
| `src/components/AgentGrid.tsx` | 6 AgentRow instances in order |
| `src/components/ExceptionQueue.tsx` | Right-column exception cards with AnimatePresence slide-in |
| `src/components/ExceptionDrawer.tsx` | Full-height drawer with CTA diff, resolve buttons |
| `src/components/CTADiffView.tsx` | Side-by-side deviation cards with severity coding |
| `src/pages/DashboardPage.tsx` | Assembles all components, wires connection hook |
| `src/pages/LandingPage.tsx` | Protocol input form + Japan tip + immediate navigation |
| `src/App.tsx` | BrowserRouter with two routes; no global AppChrome |

---

## Phase 3c Fix Pass (post-manual-testing)

Six issues addressed in a focused fix pass after Phase 3c initial completion:

1. Lucide icons replace emoji throughout
2. Approve button spinner stuck — root cause was wsHandler dropping exception_resolved event due to version-gap check; fixed by reconciling local UI state during re-snapshot
3. Streaming thoughts cleared too fast on agent_completed — now persist for 8 seconds after completion, then fade
4. Queued state messages — context-dependent "Awaiting X" text per agent
5. Queued rows tightened — `py-3` vs `py-4`, progress bar hidden when queued
6. State transitions visibility — verified useDelayedRunningToDone is applied; added back-out easing to status pill animation
