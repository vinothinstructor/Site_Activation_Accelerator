# Phase 5b — Visual Polish and Demo Prep Notes

**Status:** Complete
**Builds on:** Phase 5a + 5a-Fix-2

---

## Polish areas shipped

| # | Area | Files |
|---|------|-------|
| 1 | **Motion design tokens** — locked easing curves and durations | `lib/motion.ts` |
| 2 | **`useReducedMotion` hook** — accessibility compliance for prefers-reduced-motion | `hooks/useReducedMotion.ts` |
| 3 | **Shared-element transition** (exception card → drawer header) via Framer `layoutId` | `ExceptionQueue.tsx`, `ExceptionDrawer.tsx`, `DashboardPage.tsx` |
| 4 | **Synchronized side-by-side scrolling** — master CTA reference panel with two-column lockstep scroll | `CTADiffView.tsx` |
| 5 | **KPI count-up refinement** — easing.standard, longer duration (0.8s), scale pulse on value change | `KPIStrip.tsx` |
| 6 | **Micro-animations** — whileHover y:-1, whileTap scale:0.97 on all primary buttons; whileHover scale:1.005 on clickable agent rows; focus-visible rings | `LandingPage.tsx`, `ExceptionDrawer.tsx`, `CompletionSummary.tsx`, `AgentRow.tsx` |
| 7 | **Drawer animation tokens** — easing.enter (snappy) for slide-in; reducedMotion respected | `Drawer.tsx` |
| 8 | **Progress bar tokens** — indeterminate sweep uses easing.standard; determinate uses easing.standard + durations.medium | `AgentRow.tsx` |
| 9 | **Drawer accepts ReactNode title/subtitle** — enables motion.span with layoutId inside drawer header | `Drawer.tsx` |
| 10 | **Demo script** — 4–5 min narrative with timing, failure modes, backup video instructions | `SOLUTION1_DEMO_SCRIPT.md` |

---

## Polish areas explicitly deferred

- Sound design (out of scope; can derail demo if browser audio glitches)
- Cross-browser testing beyond Chrome (Safari is fine; demo confirmed to run there)
- Mobile responsive layouts (desktop demo only)
- Theme toggle / dark mode (not asked for)

---

## Architectural notes

### Shared-element transition (Task 3)
`LayoutGroup` wraps `DashboardPage`. `ExceptionCard` uses `motion.span` with `layoutId="exception-title-{id}"` and `"exception-description-{id}"`. `ExceptionDrawer` passes matching `motion.span` elements as the `title` and `subtitle` props to `Drawer`. When the drawer opens, Framer FLIP-animates the title/description text from their card positions into the drawer header.

### Synchronized scroll (Task 4)
Module-level `scrollSync` object in `CTADiffView.tsx` acts as a pub/sub bus for scroll position. Both `SyncScrollPanel` instances share the same object. Scrolling either panel emits a position to all listeners; each listener skips its own emitted events (source check) and sets the other panel's `scrollTop`. No context or prop drilling required.

### KPI count-up pulse (Task 5)
`AnimatedNumber` uses `framer-motion`'s `animate()` for numeric interpolation and a separate `motion.span animate={{ scale: [1, 1.04, 1] }}` for the brief scale emphasis. The pulse fires on every value change including the initial mount (0 → actual value), which gives satisfying feedback when KPIs first populate.

### Drawer title types (Task 7)
Changed `title: string` → `title: ReactNode` and `subtitle?: string` → `subtitle?: ReactNode` in `DrawerProps`. This is backward-compatible since all existing callers (result drawers) still pass strings; only `ExceptionDrawer` passes `motion.span` nodes.

---

## Visual polish review findings

- **AppChrome pulse dot**: already using `animate-pulse` at a comfortable cadence — no change needed.
- **Agent row hover**: very subtle 0.5% scale. Judges in a darkened room probably won't notice it consciously, but it gives the row a "pressable" feel.
- **KPI strip**: `$1.61M` format verified working via existing `formatter` prop.
- **Completion modal**: easing.emphasis gives the spring-in a premium feel without being theatrical.
- **Thought panel exit**: opacity fade (0.3s) is clean; no height jank since we removed height animation in Phase 5a-Fix-2.

---

## Phase 5b Fix Pass — Polish refinements

Five issues addressed from Phase 5b manual testing:

1. **Shared-element transition** — switched from multiple layoutIds (card + title + description) to a single layoutId on the outer container. Inlined the drawer structure inside ExceptionDrawer (no longer wraps generic `<Drawer>`) so the entire drawer shares the morphing layoutId with the source card. Verified LayoutGroup wraps both ExceptionQueue and ExceptionDrawer.

2. **Markdown rendering in master CTA panel** — added react-markdown + remark-gfm with custom component overrides matching the navy/teal design language. The master CTA now renders as a proper formatted document instead of raw `##` headers.

3. **Demo protocol cleaned to plain text** — removed all markdown syntax (`##`, `**`, `---`) from `demo_protocol.md`. Now uses uppercase section headings and blank lines. Reads cleanly in a textarea with no visible formatting characters.

4. **Scroll into view on master CTA toggle** — added a 300ms delayed scrollIntoView call when the user clicks "Show master CTA reference," so the expanded panel scrolls into view automatically.

5. **Back-to-home navigation** — added "← New activation" link in the AppChrome top-right. Only visible on the dashboard (when activationId is set). Resets the store and navigates to the landing page.

## Landing page improvements (Improvements 1-5)

- **Improvement 1 — Visual hierarchy:** added teal-to-navy gradient stripe at the top of the input card, Rocket icon tile next to the heading, tighter element spacing
- **Improvement 2 — Background decoration:** added very subtle (4% opacity) grid pattern overlay in the hero section
- **Improvement 4 — "Powered by IQVIA assets" row:** four asset badges (Avacare Network, GrantPlan, MIDAS, DIPA) below the input card
- **Improvement 5 — Recent activations:** three fake previous activations as social proof
- **Improvement 3 — Output preview tiles:** three tiles showing what users will get (live dashboard, inspectable output, activation package)
