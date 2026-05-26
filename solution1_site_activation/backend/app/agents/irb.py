"""
IRB Agent — Phase 3 (updated Phase 6c with hybrid LLM support).

Mock mode: templated language status from irb_response_template.json (unchanged).
Fake/cached/live mode: LLM-generated ICF drafts with cultural adaptation per country.
"""

import asyncio
import json
from pathlib import Path

from app.agents.base import AgentBase
from app.config import LLMMode, settings
from app.schemas import CountryICFStatus, IRBResult
from app.state.types import ActivationState
from app.utils.irb_rules import get_irb_playbook
from app.utils.llm_client import get_llm_client
from app.utils.llm_responses import parse_llm_irb_response
from app.utils.time import utcnow_iso

_MOCKS_DIR = Path(__file__).parent.parent / "mocks"

_LANG_NAMES: dict[str, str] = {
    "en": "English",
    "de": "German",
    "fr": "French",
    "pt": "Portuguese (Brazilian)",
    "ja": "Japanese",
}


class IRBAgent(AgentBase):
    agent_name = "irb"

    def __init__(self) -> None:
        self.llm = get_llm_client()
        with open(_MOCKS_DIR / "irb_response_template.json") as f:
            self.template = json.load(f)

    async def __call__(self, state: ActivationState):
        yield {
            "agent_statuses": {
                "irb": {
                    "state": "running",
                    "progress": None,
                    "blocked_by_exception_id": None,
                    "started_at": utcnow_iso(),
                    "completed_at": None,
                }
            }
        }

        sites = state["site_selection"].ranked_sites
        seen: set[str] = set()
        countries: list[str] = []
        for s in sites:
            if s.country not in seen:
                seen.add(s.country)
                countries.append(s.country)

        async for chunk in self.llm.stream(
            prompt="...",
            mock_file="irb_response_template.json",
            mock_context={"phase": "intro", "country_count": len(countries)},
            latency_seconds=1.5,
        ):
            self.emit_thought(chunk)

        playbook = get_irb_playbook()
        protocol_context = {
            "protocol_indication": getattr(
                state["site_selection"], "therapeutic_area_detected", "oncology"
            ),
            "protocol_phase": "III",
        }

        icf_statuses: list[CountryICFStatus] = []
        for country in countries:
            status = await self._build_country_status(
                country, protocol_context, playbook
            )
            icf_statuses.append(status)

        countries_ready = sum(1 for s in icf_statuses if s.icf_status == "ready")
        countries_pending = sum(1 for s in icf_statuses if s.icf_status == "pending")

        result = IRBResult(
            country_icf_statuses=icf_statuses,
            countries_ready=countries_ready,
            countries_pending=countries_pending,
            summary=(
                f"ICF review complete across {len(countries)} countries. "
                f"{countries_ready} ready, "
                f"{len(icf_statuses) - countries_ready - countries_pending} in draft, "
                f"{countries_pending} pending. "
                "Japan and emerging-market ICFs require additional localization and regulatory review."
            ),
        )

        yield {
            "irb": result,
            "agent_statuses": {
                "irb": {
                    "state": "done",
                    "progress": 100,
                    "completed_at": utcnow_iso(),
                }
            },
        }

    # ── LLM mode detection ────────────────────────────────────────────────────

    def _use_llm(self) -> bool:
        return settings.llm_mode != LLMMode.MOCK

    # ── Per-country status builder ────────────────────────────────────────────

    async def _build_country_status(
        self, country: str, protocol_context: dict, playbook
    ) -> CountryICFStatus:
        rule = playbook.get_rule(country)

        if not self._use_llm():
            # Mock mode: use template exactly as before
            return self._template_country_status_from_mock(country)

        if rule is None:
            return self._fallback_country_status(country)

        llm = get_llm_client()
        prompt = self._build_llm_prompt(country, rule, protocol_context)
        context = {
            "country": country,
            "protocol_indication": protocol_context.get("protocol_indication", ""),
        }

        try:
            raw = await llm.complete(
                prompt=prompt, agent_name="irb", context=context
            )
            parsed = parse_llm_irb_response(raw)
            if parsed is not None:
                return self._convert_llm_response(parsed)
            print(
                f"[IRBAgent] LLM returned malformed response for {country}, using template"
            )
        except Exception as e:
            print(f"[IRBAgent] LLM error for {country}: {type(e).__name__}: {e}")

        # Fallback: build from YAML rule
        return self._template_country_status_from_rule(country, rule)

    # ── Mock-mode template path (unchanged from Phase 6a) ─────────────────────

    def _template_country_status_from_mock(self, country: str) -> CountryICFStatus:
        tmpl = self.template["countries"].get(country)
        if tmpl is None:
            tmpl = {
                "icf_status": "pending",
                "localizations": ["English"],
                "estimated_ready_days": 21,
                "notes": "Local ICF translation under review.",
            }
        return CountryICFStatus(
            country=country,
            icf_status=tmpl["icf_status"],
            localizations=tmpl["localizations"],
            estimated_ready_days=tmpl["estimated_ready_days"],
            notes=tmpl["notes"],
        )

    # ── LLM response → internal schema conversion ─────────────────────────────

    def _convert_llm_response(self, parsed) -> CountryICFStatus:
        localizations = [
            _LANG_NAMES.get(lang, lang) for lang in parsed.languages_required
        ]
        notes = parsed.cultural_notes[:500] if parsed.cultural_notes else ""
        return CountryICFStatus(
            country=parsed.country,
            icf_status=parsed.status,
            localizations=localizations,
            estimated_ready_days=parsed.typical_approval_days,
            notes=notes,
        )

    # ── YAML-rule fallback (LLM failed but non-mock mode) ────────────────────

    def _template_country_status_from_rule(self, country: str, rule) -> CountryICFStatus:
        return CountryICFStatus(
            country=country,
            icf_status=rule.submission_status,
            localizations=[_LANG_NAMES.get(lang, lang) for lang in rule.languages_required],
            estimated_ready_days=rule.typical_approval_days,
            notes=rule.special_provisions[:200],
        )

    def _fallback_country_status(self, country: str) -> CountryICFStatus:
        return CountryICFStatus(
            country=country,
            icf_status="draft",
            localizations=["English"],
            estimated_ready_days=14,
            notes=f"No IRB guidance available for {country}",
        )

    # ── LLM prompt builder ────────────────────────────────────────────────────

    def _build_llm_prompt(self, country: str, rule, protocol_context: dict) -> str:
        return f"""You are an ethics committee specialist analyzing ICF (Informed Consent Form) requirements for {country}.

Country: {country}
Required languages: {", ".join(rule.languages_required)}
Ethics body: {rule.ethics_body}
Regulatory framework: {rule.regulatory_framework}
Typical approval timeline: {rule.typical_approval_days} days
Protocol indication: {protocol_context.get('protocol_indication', 'unknown')}
Protocol phase: {protocol_context.get('protocol_phase', 'III')}

Special provisions:
{rule.special_provisions}

Generate ICF readiness status for this country, including:
- Status (ready/draft/pending) overall
- Per-language ICF drafts with sections (study_title, purpose, procedures, risks, benefits,
  confidentiality, voluntary_participation, contact_info, special_provisions)
- Cultural adaptation notes specific to this country

Return as JSON in this exact format:
{{
  "country": "{country}",
  "languages_required": {json.dumps(rule.languages_required)},
  "typical_approval_days": {rule.typical_approval_days},
  "status": "ready|draft|pending",
  "ethics_body": "{rule.ethics_body}",
  "icf_drafts": [
    {{
      "language": "en|de|fr|pt|ja|...",
      "status": "ready|draft|pending",
      "sections": {{
        "study_title": "...",
        "purpose": "...",
        "procedures": "...",
        "risks": "...",
        "benefits": "...",
        "confidentiality": "...",
        "voluntary_participation": "...",
        "contact_info": "...",
        "special_provisions": "..."
      }}
    }}
  ],
  "cultural_notes": "..."
}}

Return ONLY the JSON. No markdown fences."""
