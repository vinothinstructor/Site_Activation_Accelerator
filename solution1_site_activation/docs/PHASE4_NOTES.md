# Phase 4 Notes — Demo Polish

**Status:** Complete
**Builds on:** Phase 3c-Fix

---

## What Phase 4 Delivers

Five enhancements that take the prototype from functionally working to feeling finished:

1. **Generic `<Drawer>` component** — reusable shell used by ExceptionDrawer and all 6 result drawers
2. **Click-to-expand result drawers** — each completed agent row opens a full-data drawer
3. **Thought Log section** — every result drawer shows the full streamed reasoning log at the bottom
4. **Completion summary modal** — appears 1.2s after all 6 agents finish, with deliverables list and CTA buttons
5. **Redesigned landing page** — navy hero, agent pillars row, redesigned input card with toggle buttons
6. **Exception drawer polish** — expandable deviation rows with synthetic line references; Modify mode with inline editor

---

## Architectural Decisions

### Generic Drawer pattern (`Drawer.tsx`)
Extracted the slide-in shell (backdrop, header, body, footer) into a single parameterized component.
Props: `open`, `onClose`, `title`, `subtitle`, `headerEyebrow`, `width`, `footer`, `headerVariant` (navy/teal/amber).
`ExceptionDrawer` and all 6 result drawers use this shell. Eliminates ~60 lines of duplicated animation code.

### `thoughtsStore.finalize()` + `finalLogs`
Phase 3c's `thoughtsStore` only buffered live chunks; there was no way to replay the thought after an agent completed.
Phase 4 adds `finalize(agent)` which snapshots the buffer into `finalLogs` before the live buffer fades away.
`wsHandler.ts` calls `finalize(event.agent)` immediately after `agent_completed` fires, before the 8-second fade timer starts.
`ThoughtLogSection` reads `getFinalLog(agent)` once on drawer open — static read, no subscription needed.
`reset()` clears both `buffers` and `finalLogs` to prevent stale data in a new activation.

### `openedAgentResult: AgentName | null` in activation store
Parallel to `openedExceptionId`. `openAgentResult(agent)` / `closeAgentResult()` actions. `reset()` clears it.
`ResultDrawerRouter` reads this and renders the correct per-agent drawer component.
Agent rows become clickable (`cursor-pointer hover:bg-gray-50`) only when `status.state === "done" && result !== null`.

### `dismissed` flag in `CompletionSummary`
Local component state — not in the store. Natural reset: whenever `activationId` changes (new activation), a
`useEffect([activationId])` resets both `open` and `dismissed` to false. No store pollution.
The 1.2s `setTimeout` before opening gives the dashboard time to reach 100% before the modal appears.

### Landing page with `AppChrome`
The new landing page mounts `<AppChrome />` so the IQVIA brand bar is consistent across routes.
On the landing page, `isConnected` is false (red dot) and `activationId` is null — the header shows the product name only.
This is expected and communicates that no activation is in progress.

---

## Visual Choices

| Element | Spec | Implementation | Notes |
|---|---|---|---|
| Result drawer header | navy | `headerVariant="navy"` (default) | Same as exception drawer |
| Completion modal background | `bg-black/40` | Matching | Slightly darker than drawers (`/30`) for emphasis |
| Completion modal animation | `scale: 0.92 → 1` with back-out easing | Matching | Same cubic-bezier as status pills |
| Landing hero gradient | `from-navy via-navy to-navy/90` | Matching | Subtle depth in the navy section |
| Agent pillars on landing | Matching dashboard icons | Same Lucide set (Building2, ClipboardCheck, etc.) | Visual consistency |
| "View details →" link | `ml-12` in spec | `ml-14` | Aligned with content width (40px icon + 16px gap) |
| Thought log in drawers | Static read of `finalLogs` | No live subscription | Drawer opens post-completion; log is frozen |

---

## Phase 4-Fix Pass

**Two bugs found during manual testing and fixed post-Phase 4:**

### Bug 1 — Backend: CTADiffPayload deviations duplicated for multi-site JP exceptions

**Root cause:** `_build_exception()` built `all_deviations` by flattening per-site:
```python
all_deviations = [d for r in proposed_redlines for d in r.deviations]
```
With 3 Japan sites each carrying the same 3-clause JP template, this produced 9 entries (3 duplicates per clause) in `payload.deviations`.

**Fix:** Added `_dedupe_deviations()` which filters by `clause_id` (first occurrence wins):
```python
unique_deviations = self._dedupe_deviations(all_deviations)
```
`affected_site_ids` still lists all 3 JP sites — only the deviation list is deduplicated.

**Also fixed:** `proposed_redline_text` was previously formatted as N per-site bullets (redundant for identical JP template). Changed to a single country-level summary via `_build_redline_text()`:
```
**Japan sites** (Site A, Site B, Site C): Japan CTA requires...
```

**Test added:** `test_contract_exception_deviations_are_deduplicated` — asserts `len(clause_ids) == len(set(clause_ids))` for 3 JP sites, and `affected_site_ids` length still 3.

---

### Bug 2 — Frontend: Modify mode used one global textarea pre-filled with per-site blob

**Problem:** The single `modificationText` textarea was pre-filled with the raw `proposed_redline_text` (which listed per-site summaries). Users couldn't target individual deviation clauses.

**Fix:** Replaced with per-deviation inline editors in `CTADiffView`:
- `CTADiffView` now accepts `modifyMode`, `deviationEdits: Record<string, string>`, `onDeviationEdit`
- Each `DeviationCard` shows "Edit proposed language" (pencil icon) in modify mode
- Clicking opens an inline `<textarea>` pre-filled with the current proposed text (or prior edit)
- Save stores the edit in `deviationEdits[clause_id]`; "EDITED" badge + teal ring appears on saved cards
- `ExceptionDrawer` footer shows "N of M edited" counter; Submit Modifications is disabled until at least 1 edited
- The resolve payload sends `{ modifications: { clause_id: edited_text, ... } }` instead of a blob string

---

## Known Rough Edges (Phase 5)

1. **No shared-element transition** — agent row → result drawer header don't animate as connected elements (`layoutId` deferred to Phase 5)
2. **Completion modal "Download Package"** — shows a browser `alert()` placeholder; Phase 5/6 hooks up real export
3. **Result drawer data is `any`-typed** — the store's agent result fields are `unknown | null`; drawers cast to `any`. Phase 5 adds typed result interfaces for IDE safety
4. **Budget drawer savings always amber** — the "Savings" cell is always amber-500; consider status-done green when savings > threshold
5. **IRB drawer no summary streaming** — IRB doesn't stream thoughts in mock mode; ThoughtLogSection always shows "No reasoning log" for IRB
6. **CompletionSummary "Sites Activated" hardcoded to 14** — should read from `siteSelection.ranked_sites.length`

---

## End-to-End Demo Arc (Verified)

1. **Landing page** — hero section loads with 3 stats, 6 agent pillars, protocol input card
2. Click "Load demo protocol →" — synopsis populates
3. Click **Start Activation** — spinner shows, POST fires, navigate to `/dashboard/:id`
4. Dashboard loads — all 6 agents show "Awaiting…" queued states with dependency text
5. Site Selection runs — progress bar fills (14 steps), thought panel shows "Querying Avacare network…"
6. Site Selection completes → 4 parallel agents start simultaneously, queued agents flip to "Ready to start" first
7. Contract Agent blocks — exception card slides into right column
8. Click exception card → drawer opens; click a deviation row → expands with synthetic line range + context
9. Click **Modify** → inline editor opens pre-filled with proposed redline text
10. (Or click **Approve**) → spinner → drawer closes when `exception_resolved` arrives via WebSocket
11. All 6 agents reach done → 1.2 seconds later, Completion Summary modal appears with back-out animation
12. Modal shows deliverables list; "Download Package" shows placeholder alert; "Continue exploring →" closes modal
13. Click any done agent row (e.g., Site Selection) → result drawer opens with ranked sites + thought log
14. Close result drawer → inspect other agents' results
15. Navigate back to `/` → start new activation → Completion modal can fire again (dismissed flag reset)

---

## File Map

| File | Change |
|---|---|
| `src/components/Drawer.tsx` | NEW — generic drawer shell |
| `src/components/ExceptionDrawer.tsx` | REFACTOR — uses Drawer; adds Modify inline editor |
| `src/components/CTADiffView.tsx` | UPDATE — expandable DeviationCard with line range + context |
| `src/components/CompletionSummary.tsx` | NEW — completion modal with deliverables |
| `src/components/AgentRow.tsx` | UPDATE — clickable when done; "View details →" link |
| `src/components/result-drawers/ThoughtLogSection.tsx` | NEW |
| `src/components/result-drawers/SiteSelectionResultDrawer.tsx` | NEW |
| `src/components/result-drawers/FeasibilityResultDrawer.tsx` | NEW |
| `src/components/result-drawers/ContractResultDrawer.tsx` | NEW |
| `src/components/result-drawers/BudgetResultDrawer.tsx` | NEW |
| `src/components/result-drawers/RegulatoryResultDrawer.tsx` | NEW |
| `src/components/result-drawers/IRBResultDrawer.tsx` | NEW |
| `src/components/result-drawers/ResultDrawerRouter.tsx` | NEW |
| `src/store/activationStore.ts` | UPDATE — `openedAgentResult`, `openAgentResult`, `closeAgentResult` |
| `src/store/thoughtsStore.ts` | UPDATE — `finalLogs`, `finalize()`, `getFinalLog()`, reset clears finalLogs |
| `src/store/wsHandler.ts` | UPDATE — calls `thoughtsStore.finalize(event.agent)` on `agent_completed` |
| `src/pages/LandingPage.tsx` | REWRITE — hero, agent pillars, redesigned input card |
| `src/pages/DashboardPage.tsx` | UPDATE — mounts CompletionSummary and ResultDrawerRouter |

---

## Phase 4-Fix-2 Pass (post-manual-testing)

Fixed semantic correctness of Reject and Modify resolution actions. Previously, all three actions (Approve/Modify/Reject) produced identical outcomes — the Contract Agent applied AI-proposed redlines to all sites regardless of the user's choice. This created a credibility risk where Reject and Modify appeared decorative.

**Changes:**

1. **`CTARedline.status` field expanded** to four values: `approved`, `modified`, `rejected_manual_handling`, `ai_default` (for non-affected sites that never went through the exception flow).

2. **`CTARedline.operator_modifications` field added** — a dict of `clause_id → user-edited text`, populated only when the redline status is `modified`.

3. **`ContractResult` exposes breakdown counts**: `sites_approved_count`, `sites_modified_count`, `sites_rejected_count`, plus a precomputed `outcome_summary` string for the dashboard.

4. **Contract Agent's post-interrupt logic now branches on resolution action:**
   - Approve → affected sites' status = `"approved"`, AI-proposed text applied
   - Modify → affected sites' status = `"modified"`, user's edited text applied per clause where `deviation_edits` dict has the clause_id; AI-proposed text where no edit. Sites with zero matching edits fall back to `"approved"`.
   - Reject → affected sites get a redline record with `status = "rejected_manual_handling"`, empty deviations list, summary noting manual legal handling. Sites stay in the program (KPI numbers stable).
   - Non-exception sites — status = `"ai_default"` (counts as "approved" in breakdown, but distinctly labeled in the drawer as "Auto-approved").

5. **Contract result drawer redesigned** to show:
   - Outcome breakdown bar chart (approved / modified / rejected counts with proportional bars)
   - Per-site rows colored by status (modified = teal ring, rejected = red tint, approved = neutral)
   - Modified rows expand to show which clauses were edited with the operator's text and EDITED badge
   - Rejected rows show a "manual handling required" callout

6. **Dashboard AgentRow Contract summary** now reads from backend's `outcome_summary` field:
   - Approve: "14 redlined"
   - Reject: "11 redlined · 3 flagged for manual handling"
   - Modify: "11 redlined · 3 with operator modifications"

7. **ExceptionDrawer payload key** corrected from `modifications` to `deviation_edits` to match backend's `resolution.payload.get("deviation_edits", {})`.

---

## Phase 4-Fix-3 Pass (post-manual-testing)

One small data fix: the synthetic site data generator had a hospital name pool too small for the 200-site dataset, causing duplicate display names. Most visibly: "National Cancer Center Tokyo" appeared twice in the Japan exception description — *"Japan site(s) (National Cancer Center Sapporo, **National Cancer Center Tokyo, National Cancer Center Tokyo**) require 3 major CTA deviations..."*

**Changes:**

1. Replaced template-based name generation (`HOSPITAL_PREFIXES_BY_COUNTRY` + `{city}` interpolation + `random.choice`) with fixed name pools (`HOSPITAL_NAMES_BY_COUNTRY`) — 15–25 unique real-world hospital names per country, with region-appropriate naming conventions.

2. Switched site name assignment from `random.choice` (allows duplicates) to `random.sample` (without replacement per country). Each country's name pool is pre-sampled once before the per-site loop, guaranteeing no repeats.

3. Added a global uniqueness assertion in `write_seed_file()` — if any duplicate names exist, generation raises `ValueError` with the duplicates listed rather than producing silently-buggy data.

4. Regenerated `sites.yaml` with all 200 site names globally unique (verified: `Total: 200, Unique: 200`). Seed remains deterministic: two consecutive runs produce byte-identical output (MD5 verified).

No agent logic, schema, or frontend changes. The exception description now shows three distinct JP hospital names.

**Tests added (53 total, all green):** `test_contract_approve_marks_affected_sites_as_approved`, `test_contract_reject_flags_japan_sites_for_manual_handling`, `test_contract_modify_applies_partial_edits` — each drives a full agent lifecycle with a mocked `interrupt()` returning the appropriate resolution.
