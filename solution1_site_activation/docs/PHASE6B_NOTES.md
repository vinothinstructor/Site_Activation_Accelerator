# Phase 6b — Hybrid LLM Contract Agent

**Date:** 2026-05-26  
**Status:** Complete (74 tests passing)

---

## Overview

Phase 6b adds a hybrid LLM layer to the Contract Agent. In non-mock modes the agent calls an LLM (real or simulated) to generate per-country CTA deviation proposals instead of returning static templates. Mock mode behavior is completely unchanged — all 10 pre-existing contract tests still pass.

---

## Track 1 — Per-Country Rules YAML

**File:** `backend/app/data/contract_country_rules.yaml`

14 rules across 6 countries. Each rule has:

```yaml
- clause_id: subject_injury_compensation
  country: JP
  clause_title: Subject Injury Compensation
  description: Japanese law requires sponsor to bear full subject injury costs
  standard_language: "Sponsor's liability for subject injuries shall be..."
  required_modification: "Sponsor shall bear full costs of all injuries..."
  playbook_action: escalate   # or auto_approve
  severity: MAJOR             # MAJOR | MODERATE | MINOR
```

**Country summary:**

| Country | Rules | Action |
|---------|-------|--------|
| JP | subject_injury_compensation, ip_rights, governing_law | escalate (all 3 MAJOR) |
| US | indemnification, publication_rights | auto_approve (both MINOR) |
| DE | data_protection, governing_law | auto_approve (MODERATE + MINOR) |
| FR | data_protection, language_requirement | auto_approve (MODERATE + MINOR) |
| UK | data_protection, research_governance | auto_approve (both MODERATE) |
| BR | data_protection, subject_compensation | auto_approve (both MODERATE) |

**`ContractPlaybook`** (`backend/app/utils/contract_rules.py`):

```python
playbook = get_playbook()
playbook.get_escalation_rules("JP")    # → 3 ContractRule objects
playbook.get_auto_approve_rules("US")  # → 2 ContractRule objects
playbook.get_rules_for_country("DE")   # → all rules for country
```

---

## Track 2 — LLM Response Schemas

**File:** `backend/app/utils/llm_responses.py`

```python
class LLMDeviationProposal(BaseModel):
    clause_id: str
    clause_title: str
    original_text: str
    proposed_text: str
    reasoning: str      # LLM field name; maps to CTADeviation.reason
    severity: str       # Uppercase from LLM; lowercased for CTADeviation
    confidence: float = 0.85

class LLMContractResponse(BaseModel):
    country: str
    deviations: list[LLMDeviationProposal]
    overall_summary: str = ""
```

**Key field mappings (LLM → CTADeviation):**

| LLM field | CTADeviation field | Transform |
|-----------|-------------------|-----------|
| `reasoning` | `reason` | rename |
| `severity` | `severity` | `.lower()` |

**`parse_llm_contract_response(raw)`:**
- Strips markdown code fences (` ```json ... ``` `)
- Parses JSON → validates with Pydantic
- Returns `None` on any parse/validation failure (agent falls back to templates)

---

## Track 3 — FakeLLMClient

**File:** `backend/app/utils/llm_client.py`

`FakeLLMClient` generates deterministic, realistic JSON responses without any Azure/network dependency. Designed for:
- Local development on machines without Azure credentials
- CI test environments
- Pre-caching (can populate `llm_responses.json` that `CachedLLMClient` replays)

**Behavior:**
- `agent_name="contract"`: builds country-appropriate deviation JSON from YAML rules
- Unknown agent: returns `"__MOCK_FALLBACK__"`
- Same `(prompt, agent_name, context)` → always same response (deterministic)
- Writes to cache file identically to `LiveLLMClient`

**`LLMMode` enum** (`backend/app/config.py`):

```python
class LLMMode(str, Enum):
    MOCK = "mock"       # Template-based, no LLM call (default)
    FAKE = "fake"       # FakeLLMClient — deterministic, no Azure needed
    CACHED = "cached"   # Replay pre-captured responses
    LIVE = "live"       # Real-time Azure OpenAI
```

---

## Track 4 — Contract Agent Refactor

**File:** `backend/app/agents/contract.py`

Three new methods:

```python
def _use_llm(self) -> bool:
    return settings.llm_mode != LLMMode.MOCK

async def _get_deviations_for_rules(
    self, rules, country, llm, protocol_context
) -> list[CTADeviation]:
    # Calls LLM → parse → CTADeviation list
    # Falls back to _template_deviations_for_country() on any failure

def _build_llm_prompt(self, country, rules, protocol_context) -> str:
    # JSON format instruction + country + rules + protocol context
    # Includes clause_id values so LLM knows which deviations to return

def _template_deviations_for_country(self, country: str) -> list[CTADeviation]:
    # EU_GDPR countries → EU_GDPR template
    # Others → STANDARD template
```

**Code path separation:**

```
_use_llm() == False (mock mode)
    └── _build_redline() / _build_exception_redline()   ← unchanged

_use_llm() == True (fake/cached/live)
    └── _get_deviations_for_rules()
            ├── LLM returns valid JSON → CTADeviation list from parsed response
            └── LLM fails / malformed → _template_deviations_for_country() fallback
```

Mock mode is completely isolated — all 10 pre-existing contract tests pass unchanged.

---

## Track 5 — Pre-Cache Script

**File:** `backend/scripts/precache_llm_responses.py`

Populates `backend/app/cache/llm_responses.json` for `LLM_MODE=cached` demo replay.

```bash
# On personal MacBook (no Azure):
LLM_MODE=fake uv run python scripts/precache_llm_responses.py

# On office laptop (with Azure access):
LLM_MODE=live uv run python scripts/precache_llm_responses.py
```

Both produce the same cache structure; fake mode generates deterministic responses that are indistinguishable in structure from live responses.

**Confirmed run output (fake mode):**
```
Pre-cache run in LLM_MODE=fake
Initial cache entries: 0
  OK  JP (3 rules)
  OK  US (2 rules)
  OK  DE (2 rules)
  OK  FR (2 rules)
  OK  UK (2 rules)
  OK  BR (2 rules)
Cache entries: 0 -> 6 (+6 new)
```

---

## Track 6 — Tests

**New test files:**

### `backend/tests/test_fake_llm_client.py` (7 tests)

| Test | Verifies |
|------|---------|
| `test_fake_contract_japan_returns_three_deviations` | JP → 3 deviations, MAJOR present |
| `test_fake_contract_us_returns_auto_approve_deviations` | US → 2 deviations |
| `test_fake_contract_deterministic_same_context_same_response` | Identical inputs → identical output |
| `test_fake_falls_back_for_unknown_agent` | Unknown agent → `__MOCK_FALLBACK__` |
| `test_fake_writes_to_cache` | Cache entry count increases |
| `test_fake_response_is_valid_json` | Response is parseable JSON with required keys |
| `test_fake_all_deviations_have_required_fields` | All 6 countries: clause_id, original_text, proposed_text, valid severity |

### `backend/tests/test_contract_llm.py` (11 tests)

| Test | Verifies |
|------|---------|
| `test_contract_rules_japan_has_three_escalation_rules` | JP playbook: 3 escalation rules, correct clause IDs |
| `test_contract_rules_us_has_no_escalation` | US has no escalate rules |
| `test_contract_rules_us_has_two_auto_approve` | US has 2 auto_approve rules |
| `test_mock_mode_does_not_use_llm` | `_use_llm()` returns False in mock mode |
| `test_fake_mode_uses_llm` | `_use_llm()` returns True in fake mode |
| `test_get_deviations_for_rules_fake_mode` | JP in fake mode → 3 CTADeviation objects with all fields |
| `test_get_deviations_falls_back_on_malformed_response` | Garbage LLM response → list returned, no crash |
| `test_get_deviations_falls_back_on_llm_exception` | LLM raises RuntimeError → list returned, no crash |
| `test_build_llm_prompt_contains_country_and_rules` | Prompt includes country, clause IDs, protocol context, JSON format instruction |

**Total test count: 74** (was 58 before Phase 6b, +16 new)

---

## Demo Strategy

| Environment | LLM_MODE | How |
|-------------|----------|-----|
| Personal MacBook (no Azure) | `fake` | `LLM_MODE=fake uv run uvicorn ...` |
| Office laptop (with Azure) | `live` (precache), then `cached` | Run precache script once; demo in cached mode |
| Demo day (any machine) | `cached` | Replay pre-captured responses — zero latency, zero network dependency |

**Switching modes at runtime** (no restart needed):

```bash
curl -X POST http://localhost:8001/system/llm-mode \
  -H "Content-Type: application/json" \
  -d '{"mode": "fake"}'
```

Or use the LLM Mode Toggle in the UI top-right corner.

---

## Frontend Changes

### `LLMModeToggle.tsx` — 4-Mode Toggle

| Mode | Icon | Color | Description |
|------|------|-------|-------------|
| mock | Cpu | gray | Template responses, no LLM |
| fake | TestTube | purple | Deterministic realistic responses |
| cached | Database | teal | Pre-captured replay |
| live | Zap | amber | Real-time Azure OpenAI |

- Polls `GET /api/system/llm-mode` on mount
- `POST /api/system/llm-mode` on mode switch
- Dropdown shows sublabel (e.g. "No LLM calls" / "Deterministic" / "Replay" / "Azure OpenAI")

Vite proxy note: `/api/system/*` rewrites to `/system/*` before reaching backend. System router prefix is `/system` (not `/api/system`).

---

## Next Phase

Phase 6c — Regulatory + IRB hybrid LLM (same pattern: YAML rules, FakeLLMClient agent, pre-cache, tests).
