# Phase 2 Notes

## What was built

A real Site Selection Agent with a four-stage pipeline:
1. **Filter** — deterministic Python, by target country
2. **Score** — deterministic weighted formula (TA match 40pts, enrollment 25pts, screen failure 15pts, regulatory ease 10pts, Avacare 10pts)
3. **Rank** — top 14 by score
4. **Reason** — LLM (or mock template) generates per-site narrative, run in parallel via `asyncio.gather`

## Architectural decisions

**Pydantic `.model_dump()` instead of `.dict()`:** The prompt showed `.dict()` (Pydantic v1 API). We're on Pydantic v2.13.4, so `.model_dump()` is used throughout. The behavior is identical.

**`therapeutic_areas` carried through to `RankedSite`:** The prompt's `RankedSite` sketch didn't explicitly include all `Site` fields. We carry all `Site` fields through to `RankedSite` so the dashboard can display therapeutic area badges and Avacare status without re-fetching.

**`SiteSelectionResult` returned directly from `/activations`:** Phase 1 wrapped the result in `ActivationResponse` which included a server-generated `activation_id`. Phase 2 drops the wrapper and returns `SiteSelectionResult` directly. The `activation_id` is now generated client-side using `crypto.randomUUID()` in LandingPage, and the result is stored in `sessionStorage` under that key. The DashboardPage reads from sessionStorage via `useActivationResult(id)`.

**Template rule evaluation stops at first match:** The `_render_templated_mock` method evaluates rules in order and uses the first matching template. Japan wins before top-performer rules because `{"site.country": "JP"}` is checked before `{"rank": [1,2,3]}`. This means a Rank-1 Japan site gets the Japan template, not the top-performer template. This is the right call for demo correctness.

**`_matches_condition` handles boolean values explicitly:** Python's `bool` is a subclass of `int`, so `True == 1` evaluates to True. The matcher now has an explicit `isinstance(expected, bool)` check before integer comparison to prevent `avacare_network_member: true` from accidentally matching `rank: 1`.

## Site #11 change from Phase 1

In Phase 1, the mock always returned a hand-curated ranking where Site #11 was `National Cancer Center Tokyo (JP)`. In Phase 2, the real scoring algorithm produces a data-driven ranking. For the full 6-country NSCLC demo query, Japan sites now appear at ranks 1, 2, and 6 — because Japan's National Cancer Center Sapporo has perfect enrollment performance (100%) and extremely low screen failure (8%).

**Impact on Phase 4:** The Contract Agent exception trigger in Phase 4 should detect `country == "JP"` (any Japan site in the ranked list), not rely on hard-coded position 11. The Phase 1 mock file `site_selection_response.json` is preserved for reference but is no longer called by the agent.

**Duplicate site names:** Two sites in the generated data share the name "National Cancer Center Tokyo" (SITE_173 and SITE_194) with different PIs and metrics. This is a coincidence in the generation script. They are legitimately different sites — different `site_id`, different PIs, different performance metrics. The generation script could be updated to add a disambiguation suffix (e.g., "-A", "-B") but it's a cosmetic issue only.

## Mock template engine observations

The `_render_templated_mock` regex `{([a-zA-Z0-9_.]+)}` handles dotted path access correctly. Template selection is order-dependent — the Japan rule must precede the top-performer rule, otherwise a top-3 Japan site would get the generic top-performer template instead of the Japan-specific one (which includes the PMDA CTA language needed for Phase 4).

## Test coverage

7 tests written and passing:
- `test_filters_by_target_countries` — country filter is exact
- `test_detects_oncology_from_synopsis` — keyword detection
- `test_oncology_specialist_sites_rank_higher` — scoring formula prioritizes TA match
- `test_japan_site_appears_for_japan_oncology_protocol` — guards Phase 4 exception trigger
- `test_reasoning_varies_by_country` — Japan template includes PMDA language
- `test_result_contains_therapeutic_area_detected` — schema field present
- `test_different_countries_give_different_sites` — mock mode is input-responsive

## Frontend dashboard

The DashboardPage now shows a clean table (shadcn Table component) with:
- Summary bar: candidates evaluated, sites selected, therapeutic area
- Country distribution chips with flag emojis
- Per-site rows: rank, name + PI + therapeutic areas + Avacare badge, location, color-coded score badge, reasoning text

**shadcn Table path issue:** `pnpm dlx shadcn@latest add table` wrote the component to the literal path `@/components/ui/table.tsx` (did not resolve the alias). File was manually moved to `src/components/ui/table.tsx`. Same fix needed for future shadcn component additions.

## Rough edges for later phases

- **sessionStorage activation storage:** survives page refresh but not new browser tab. Phase 3 adds a proper state management layer when WebSockets are introduced.
- **Latency: ~3s total (200ms × 14 sites, parallel).** Matches the 3–4s target from the prompt.
- **No retry logic on the activation POST.** If the backend times out, the user sees an error message. Phase 6 adds failure-mode handling.
- **`total_candidates_evaluated` from the full 6-country query is 146** (all sites in the 6 countries). The Phase 1 mock showed 47 — that was an arbitrary number in the canned response. 146 is more accurate.
