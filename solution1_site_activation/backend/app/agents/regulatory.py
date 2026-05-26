"""
Regulatory Agent — Phase 3 (updated Phase 6c with hybrid LLM support).

Mock mode: uses templated checklists from regulatory_response_template.json (unchanged).
Fake/cached/live mode: calls LLM with per-country rules and protocol context,
parses structured response, falls back to templates on any LLM failure.
"""

import asyncio
import json
from pathlib import Path

from app.agents.base import AgentBase
from app.config import LLMMode, settings
from app.schemas import (
    RegulatoryChecklistItem,
    RegulatoryCountryStatus,
    RegulatoryResult,
)
from app.state.types import ActivationState
from app.utils.llm_client import get_llm_client
from app.utils.llm_responses import parse_llm_regulatory_response
from app.utils.regulatory_rules import get_regulatory_playbook
from app.utils.time import utcnow_iso

_MOCKS_DIR = Path(__file__).parent.parent / "mocks"

_COUNTRY_NAMES: dict[str, str] = {
    "US": "United States",
    "DE": "Germany",
    "FR": "France",
    "UK": "United Kingdom",
    "BR": "Brazil",
    "JP": "Japan",
}

# Map LLM-returned item statuses to the internal Literal values
_ITEM_STATUS_MAP: dict[str, str] = {
    "ready": "complete",
    "complete": "complete",
    "in_progress": "in_progress",
    "pending": "in_progress",
    "blocked": "blocked",
}


class RegulatoryAgent(AgentBase):
    agent_name = "regulatory"

    def __init__(self) -> None:
        self.llm = get_llm_client()
        with open(_MOCKS_DIR / "regulatory_response_template.json") as f:
            self.template = json.load(f)

    async def __call__(self, state: ActivationState):
        yield {
            "agent_statuses": {
                "regulatory": {
                    "state": "running",
                    "progress": 0,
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
            mock_file="regulatory_response_template.json",
            mock_context={
                "phase": "intro",
                "country_count": len(countries),
                "country_list": ", ".join(countries),
            },
            latency_seconds=1.2,
        ):
            self.emit_thought(chunk)

        playbook = get_regulatory_playbook()
        protocol_context = {
            "protocol_indication": getattr(
                state["site_selection"], "therapeutic_area_detected", "oncology"
            ),
            "protocol_phase": "III",
        }

        country_statuses: list[RegulatoryCountryStatus] = []
        total = len(countries)

        for i, country in enumerate(countries):
            status = await self._build_country_status(
                country, protocol_context, playbook
            )
            country_statuses.append(status)

            yield {
                "agent_statuses": {
                    "regulatory": {"progress": int((i + 1) / total * 100)}
                }
            }
            await asyncio.sleep(0.8 / total)

        countries_on_track = sum(
            1 for cs in country_statuses if cs.overall_status == "green"
        )

        result = RegulatoryResult(
            country_statuses=country_statuses,
            total_countries=total,
            countries_on_track=countries_on_track,
        )

        yield {
            "regulatory": result,
            "agent_statuses": {
                "regulatory": {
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
    ) -> RegulatoryCountryStatus:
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
                prompt=prompt, agent_name="regulatory", context=context
            )
            parsed = parse_llm_regulatory_response(raw)
            if parsed is not None:
                return self._convert_llm_response(parsed)
            print(
                f"[RegulatoryAgent] LLM returned malformed response for {country}, using template"
            )
        except Exception as e:
            print(
                f"[RegulatoryAgent] LLM error for {country}: {type(e).__name__}: {e}"
            )

        # Fallback: build from YAML rule
        return self._template_country_status_from_rule(country, rule)

    # ── Mock-mode template path (unchanged from Phase 6a) ─────────────────────

    def _template_country_status_from_mock(self, country: str) -> RegulatoryCountryStatus:
        tmpl = self.template["countries"].get(country)
        if tmpl is None:
            tmpl = {
                "country_name": _COUNTRY_NAMES.get(country, country),
                "overall_status": "amber",
                "checklist": [
                    {
                        "item": "Regulatory authority submission",
                        "status": "in_progress",
                        "note": "Local regulatory pathway under review.",
                        "estimated_completion_days": 30,
                    }
                ],
            }
        checklist = [RegulatoryChecklistItem(**item) for item in tmpl["checklist"]]
        return RegulatoryCountryStatus(
            country=country,
            country_name=tmpl["country_name"],
            overall_status=tmpl["overall_status"],
            checklist=checklist,
        )

    # ── LLM response → internal schema conversion ─────────────────────────────

    def _convert_llm_response(self, parsed) -> RegulatoryCountryStatus:
        checklist = [
            RegulatoryChecklistItem(
                item=item.item,
                status=_ITEM_STATUS_MAP.get(item.status, "in_progress"),
                note=item.notes or "",
                estimated_completion_days=14,
            )
            for item in parsed.checklist
        ]
        return RegulatoryCountryStatus(
            country=parsed.country,
            country_name=_COUNTRY_NAMES.get(parsed.country, parsed.country),
            overall_status=parsed.status,
            checklist=checklist,
            submission_notes=parsed.submission_notes or "",
            risks_identified=parsed.risks_identified or [],
        )

    # ── YAML-rule fallback (LLM failed but non-mock mode) ────────────────────

    def _template_country_status_from_rule(self, country: str, rule) -> RegulatoryCountryStatus:
        status_map = {"low": "green", "medium": "green", "high": "amber"}
        checklist = [
            RegulatoryChecklistItem(
                item=item,
                status="complete",
                note="",
                estimated_completion_days=rule.timeline_days,
            )
            for item in rule.checklist_items
        ]
        return RegulatoryCountryStatus(
            country=country,
            country_name=_COUNTRY_NAMES.get(country, country),
            overall_status=status_map.get(rule.complexity, "green"),
            checklist=checklist,
        )

    def _fallback_country_status(self, country: str) -> RegulatoryCountryStatus:
        return RegulatoryCountryStatus(
            country=country,
            country_name=_COUNTRY_NAMES.get(country, country),
            overall_status="amber",
            checklist=[],
        )

    # ── LLM prompt builder ────────────────────────────────────────────────────

    def _build_llm_prompt(self, country: str, rule, protocol_context: dict) -> str:
        return f"""You are a regulatory affairs specialist analyzing a clinical trial submission for {country}.

Country: {country}
Regulatory authority: {rule.authority_full} ({rule.authority})
Submission type: {rule.submission_type_full}
Protocol indication: {protocol_context.get('protocol_indication', 'unknown')}
Protocol phase: {protocol_context.get('protocol_phase', 'III')}
Complexity: {rule.complexity}
Typical timeline: {rule.timeline_days} days

Required checklist items:
{chr(10).join(f"- {item}" for item in rule.checklist_items)}

Special requirements:
{rule.special_requirements}

Generate a regulatory submission status report for this country. For each checklist item, assign a status
("ready" if it's straightforward, "in_progress" if it requires coordination like pre-submission meetings,
"pending" if it's awaiting something). Identify any risks specific to this country's regulatory pathway.

Status overall: "green" if low/medium complexity with no major risks, "amber" if high complexity or risks
exist, "red" only for blocking issues.

Return as JSON in this exact format:
{{
  "country": "{country}",
  "authority": "{rule.authority}",
  "submission_type": "{rule.submission_type}",
  "status": "green|amber|red",
  "timeline_days": {rule.timeline_days},
  "checklist": [
    {{"item": "...", "status": "ready|in_progress|pending", "notes": "..."}}
  ],
  "submission_notes": "...",
  "risks_identified": ["..."]
}}

Return ONLY the JSON. No markdown fences, no preamble."""
