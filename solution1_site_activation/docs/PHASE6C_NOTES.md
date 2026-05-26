# Phase 6c — Regulatory + IRB Hybrid LLM Integration

**Date:** 2026-05-26  
**Status:** Complete (96 tests passing, fix pass applied)

---

## What shipped

### Regulatory Agent hybrid LLM

- `regulatory_country_rules.yaml` — 6 countries: US (FDA/IND), DE/FR (CTR via BfArM/ANSM), UK (MHRA/CTA), BR (ANVISA), JP (PMDA/Article 14)
- Complexity ratings: US=low, DE/FR/UK=medium, BR/JP=high
- JP and BR auto-flag as "amber" status; US/DE/FR/UK as "green"
- LLM generates per-country submission packets with risks list for high-complexity countries
- Schema adaptation: `LLMRegulatoryChecklistItem.status` ("ready"/"in_progress"/"pending") mapped to `RegulatoryChecklistItem.status` Literal ("complete"/"in_progress"/"blocked")
- `_ITEM_STATUS_MAP`: ready→complete, in_progress→in_progress, pending→in_progress, blocked→blocked

### IRB Agent hybrid LLM

- `irb_country_rules.yaml` with language requirements per country
- Languages: US/UK=en only; DE=en+de; FR=en+fr; BR=en+pt; JP=en+ja
- Submission status per country: US/DE/FR/UK=ready, BR=draft, JP=pending
- LLM generates ICF drafts with cultural adaptation per country
- Schema adaptation: language codes (["en","ja"]) → display names (["English","Japanese"]) via `_LANG_NAMES` map
- JP cultural notes include Article 20 no-fault compensation reference; BR includes CONEP format guidance; FR includes Toubon Law reference

### Pydantic response schemas (`utils/llm_responses.py`)

Four new classes added alongside existing contract schemas:

| Class | Purpose |
|-------|---------|
| `LLMRegulatoryChecklistItem` | One checklist item (item, status, notes) |
| `LLMRegulatoryCountryResponse` | Full regulatory packet (country, authority, checklist, risks_identified) |
| `LLMIRBCountryResponse` | Full IRB response (country, languages, icf_drafts, cultural_notes) |
| `LLMICFLanguageDraft` | Per-language ICF section content |

Both `parse_llm_regulatory_response()` and `parse_llm_irb_response()` strip markdown fences and return None on any parse/validation failure.

### FakeLLMClient extensions (`utils/llm_client.py`)

Now handles three agent names:

| `agent_name` | Response source |
|-------------|----------------|
| `"contract"` | Per-country YAML contract rules (Phase 6b) |
| `"regulatory"` | Per-country YAML regulatory rules (Phase 6c) |
| `"irb"` | Per-country YAML IRB rules (Phase 6c) |
| anything else | `"__MOCK_FALLBACK__"` |

New helpers: `_fake_regulatory_response()`, `_fake_irb_response()`, `_fake_icf_sections()`, `_icf_text()`, `_special_provisions_for()`

### Cache expansion

- Pre-cache script extended with `REGULATORY_CONTEXTS` and `IRB_CONTEXTS` (6 countries each)
- Running `LLM_MODE=fake uv run python scripts/precache_llm_responses.py` adds 12 new entries
- Total cache entries after pre-cache run: 32 (6 contract + 12 regulatory + 6 IRB + prior test entries)
- Cached mode demo now produces rich LLM-style output across all 3 document-producing agents

### Schema field name discrepancies handled

The actual internal schemas (`app/schemas.py`) differ from the prompt's pseudocode — these were adapted:

| LLM field | Internal schema field | Notes |
|-----------|-----------------------|-------|
| `status: "ready"` | `status: "complete"` | `RegulatoryChecklistItem` Literal |
| `notes: str` | `note: str` | singular in internal schema |
| — | `estimated_completion_days: int` | hardcoded to 14 for LLM path |
| `country_name` | `country_name: str` | populated from `_COUNTRY_NAMES` dict |
| `status: str` | `overall_status: str` | `RegulatoryCountryStatus` field name |
| `languages_required: list[str]` | `localizations: list[str]` | converted from codes to full names |
| `typical_approval_days` | `estimated_ready_days` | `CountryICFStatus` field name |
| `status` | `icf_status` | `CountryICFStatus` field name |

### Tests

**`tests/test_regulatory_llm.py`** — 11 tests:
- Playbook load, JP high complexity, US low complexity, all 6 countries
- `parse_llm_regulatory_response()`: valid JSON, malformed → None, markdown fence stripping
- FakeLLMClient: JP → amber + 3 risks, US → green + 0 risks, BR → amber + ANVISA, all 6 valid

**`tests/test_irb_llm.py`** — 11 tests:
- Playbook load, JP requires Japanese, JP pending, US English-only, all 6 countries
- `parse_llm_irb_response()`: valid JSON with 2 ICF drafts, malformed → None
- FakeLLMClient: JP → Japanese draft + Article 20 cultural notes, US → 1 EN draft, BR → Portuguese + CONEP notes, all 6 valid with sections

**Total test count: 96** (was 74 before Phase 6c, +22 new)

---

## Demo strategy unchanged from 6b

| Environment | LLM_MODE | How |
|-------------|----------|-----|
| Personal MacBook (no Azure) | `fake` | `LLM_MODE=fake uv run uvicorn ...` |
| Office laptop (with Azure) | `live` (precache), then `cached` | Run precache script once |
| Demo day (any machine) | `cached` | Replay — zero latency, zero network |

---

## Mock mode regression

Both Regulatory and IRB agents were refactored with strict mode separation:

- `_use_llm()` returns `settings.llm_mode != LLMMode.MOCK`
- Mock mode uses `_template_country_status_from_mock()` which reads from `regulatory_response_template.json` / `irb_response_template.json` identically to pre-Phase-6c
- All 10 original Regulatory + IRB tests pass unchanged

---

## Fake vs mock output quality

Fake mode is noticeably richer than mock mode:

**Regulatory (fake mode):**
- JP: PMDA-specific amber flag, 3 risks (pre-submission consultation, translation timeline, FMA), per-item status differentiation (pre-consultation items get "in_progress")
- BR: ANVISA-specific amber flag, 3 risks (CONEP timeline, Portuguese translation, tax docs)
- US/DE/FR/UK: green status, full checklist with accurate authority names

**IRB (fake mode):**
- JP: Two ICF drafts (en + ja), cultural notes mentioning Article 20 no-fault compensation and family involvement in decision-making
- BR: Two ICF drafts (en + pt), CONEP format and expense-only compensation notes
- FR: Two ICF drafts (en + fr), Toubon Law binding French version note
- DE/UK: Language-appropriate drafts

---

## After Phase 6c

All 3 document-producing agents (Contract, Regulatory, IRB) support hybrid LLM with the 4-mode matrix. The remaining 3 agents (Site Selection, Feasibility, Budget) remain rule-based by design — deterministic logic is more credible for site scoring and cost estimation.

Ready for: final cached-mode dry run → transfer to office laptop → Azure precache → Solution 2 or 3.

---

## Phase 6c Fix Pass — Country Diversity + JP HTML Enhancement

Two issues from manual testing:

### Issue 1: Germany missing from Site Selection

The Site Selection algorithm ranked sites globally by score. With 70 US sites and 20 JP sites in the data,
DE (18 sites available, 72% Avacare members) got statistically squeezed out of the top 14. Regulatory and
IRB drawers showed only 5 countries instead of 6.

**Fix:** Two-phase selection algorithm in `_select_with_diversity()`. Phase 1: pick highest-scoring site
from each target country (guarantees diversity). Phase 2: fill remaining slots with next-highest-scoring
globally. Re-sort by score so rank 1 is still the highest-scoring site overall. Mirrors real CRO behavior
where every country gets at least one site for regulatory diversity.

After fix: Site Selection top 14 always includes at least 1 site from each demo country (US, DE, FR, UK, BR, JP).
Regulatory and IRB drawers correctly show "X of 6 countries".

### Issue 2: JP regulatory HTML packet too thin

The downloaded JP submission packet had:
- All checklist items showing "14d" (hardcoded fallback in schema mapping)
- Notes column empty for every item
- No risks section despite LLM producing PMDA-specific risks
- No prominent display of authority (PMDA) or submission type (Article 14 IND)

**Fix:** Document generator (`documents/regulatory.py`) now renders:
- **Authority block** at top: PMDA + "Pharmaceuticals and Medical Devices Agency" + "Article 14 Investigational Drug Application" + 90-day timeline
- **Real per-item timelines** based on item status: `complete` → "✓ done", `in_progress` → `max(7, timeline_days // 4)` days (22d for JP), `blocked` → full timeline
- **Risks Identified section** with country-specific risks (PMDA pre-consultation 60-90 days, Japanese translation timeline, Foreign Manufacturer Accreditation)
- **Country-Specific Submission Notes** section with LLM-generated guidance

`RegulatoryCountryStatus` state model (`schemas.py`) extended with two new defaulted fields:
- `submission_notes: str = ""` — LLM's country-specific submission guidance
- `risks_identified: list[str] = Field(default_factory=list)` — LLM-identified risks

Regulatory agent's `_convert_llm_response()` populates both from `LLMRegulatoryCountryResponse`.
All existing tests pass (defaults ensure backward compatibility).
