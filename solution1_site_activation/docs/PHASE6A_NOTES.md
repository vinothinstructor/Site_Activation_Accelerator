# Phase 6a — LLM Cache, Document Package, Toggles & Post-Completion

## Track 1 — LLM Cache Infrastructure

**`backend/app/config.py`**
- Added `LLMMode` enum: `MOCK`, `CACHED`, `LIVE`
- `Settings.llm_mode` now typed as `LLMMode` (default `MOCK`)

**`backend/app/cache/llm_responses.json`** — persistent cache file (starts as `{}`)

**`backend/app/utils/llm_cache.py`**
- `LLMCache`: SHA-256 key (first 32 chars) from `agent|prompt|context_json`
- `LLMCacheMiss` exception raised in CACHED mode on miss
- Global `get_cache()` accessor

**`backend/app/utils/llm_client.py`**
- `CachedLLMClient`: looks up cache, raises `LLMCacheMiss` on miss
- `LiveLLMClient`: calls Azure OpenAI, writes result to cache
- `get_llm_client()` dispatches by `LLMMode` enum

**`backend/app/routers/system.py`**
- `GET /api/system/llm-mode` → returns current mode
- `POST /api/system/llm-mode` → switches mode at runtime (resets on server restart)

**`backend/scripts/precache_llm_responses.py`** — skeleton precache runner

---

## Track 2 — HTML Document Generation

All generators live in `backend/app/documents/`. They take `state: dict` (raw `ActivationContext.state`), access Pydantic model values by attribute after `state.get("key")`.

| File | Returns |
|------|---------|
| `base.py` | `doc_header`, `doc_footer`, `doc_meta` helpers |
| `executive_summary.py` | `00_executive_summary.html` |
| `site_rankings.py` | `01_site_selection/site_rankings.html` |
| `feasibility_report.py` | `01_site_selection/feasibility_report.html` |
| `contracts.py` | `02_contracts/cta_template_master.html` + per-site CTAs |
| `budgets.py` | `03_budgets/budget_summary.html` + `budget_detail.html` |
| `regulatory.py` | `04_regulatory/[country]_submission_packet.html` per country |
| `icf.py` | `05_icf/[country]_icf.html` per country |
| `audit_trail.py` | `06_audit_trail.html` |
| `readme.py` | `README.html` |

**Key schema field notes (differ from prompt):**
- `feas.overall_feasibility` lowercase, `feas.risk_flags[].severity` uppercase for display
- `regulatory.country_statuses[].overall_status` (not `.status`)
- `irb.country_icf_statuses` (not `.country_statuses`), `cs.localizations`, `cs.estimated_ready_days`
- `contract.sites_approved_count / sites_modified_count / sites_rejected_count` (no `outcome_breakdown`)

---

## Track 3 — ZIP Package + Download Endpoint

**`backend/app/documents/package.py`**
- `build_activation_package(state: dict) -> bytes`
- Calls all generators, writes to `io.BytesIO` + `zipfile.ZipFile(ZIP_DEFLATED)`

**`backend/app/routers/activations.py`**
- Added `GET /api/activations/{id}/package`
- Returns `StreamingResponse` with `application/zip`, only if `ctx.status == "completed"`

---

## Track 4 — LLM Mode Toggle + Info Icons

**`frontend/src/components/LLMModeToggle.tsx`**
- Polls `GET /api/system/llm-mode` on mount
- Dropdown menu switches mode via `POST /api/system/llm-mode`
- Shows Mock (gray), Cached (teal), Live (amber) with icons
- Added to `AppChrome` right side

**`frontend/src/components/InfoIcon.tsx`**
- 17 predefined entries with `demo_mock`, `demo_cached?`, `production` sections
- Tooltip positioned above with click-outside-to-close
- IDs: kpi-day, kpi-cost-saved, kpi-activation, agent-*, exception-cta-deviation, result-*, landing-*, completion-*

**Added info icons to:**
- `KPIStrip.tsx` — Day, Activation, Cost Saved cells
- `AgentRow.tsx` — each agent label row
- `ExceptionDrawer.tsx` — exception severity label
- `SiteSelectionResultDrawer.tsx`, `ContractResultDrawer.tsx`, `BudgetResultDrawer.tsx` — drawer titles
- `CompletionSummary.tsx` — Download Package and Send to Sponsor buttons

---

## Track 5 — Post-Completion Panels

**`frontend/src/components/PostCompletionPanels.tsx`**
- Appears after all 6 agents complete (with 400ms delay)
- `grid-cols-3` layout in DashboardPage main area (`col-span-3`)

**`frontend/src/components/ContractExecutionPanel.tsx`**
- Shows approved / modified / rejected counts from `contract.sites_*_count`
- "Send to DocuSign" CTA

**`frontend/src/components/BudgetNegotiationPanel.tsx`**
- Shows savings vs baseline, lists sites above benchmark threshold
- "Send Opening Proposals" CTA

**`frontend/src/components/RegulatorySubmissionPanel.tsx`**
- Shows per-country status from `regulatory.country_statuses[].overall_status`
- "File Submissions" CTA

**`CompletionSummary.tsx`** — Download Package button now links to `GET /api/activations/{id}/package`

---

## Verification

- All 53 backend tests pass: `uv run pytest tests/ -v`
- Frontend build clean: `pnpm build` (TypeScript + Vite)

---

## Phase 6a Fix Pass

Two bugs surfaced during manual testing:

### Bug 1: Audit trail crash

`generate_audit_trail()` was calling `html.escape()` on `exception.resolution` (a structured Pydantic model), which fails because `escape()` only accepts strings. The audit trail is HTML (not Markdown), so resolution fields need explicit extraction.

**Fix:**
- Extracted `_resolution_html()` helper that safely reads `action` and `payload.deviation_edits` from Pydantic model or dict via `getattr`/`.get()` — no `html.escape()` on the raw object
- Split inner logic into `_generate_audit_trail_inner()` wrapped by a try/except in `generate_audit_trail()` — fallback returns a minimal HTML page so future bugs never crash the ZIP download
- Added 5 unit tests in `backend/tests/test_audit_trail.py` covering: no exceptions, pending exception, resolved exception, operator modifications, and error fallback path

### Bug 2: No download after completion modal dismissed

Once the Completion Modal was closed, users had no way to download the package again.

**Fix:**
- Added "Download package" teal button to `AppChrome` right side — appears only when all 6 agents are `done`
- Button uses `fetch()` + `URL.createObjectURL()` to trigger browser download (filename from `Content-Disposition` header)
- Same `/api/activations/{id}/package` endpoint as the Completion Modal anchor link
