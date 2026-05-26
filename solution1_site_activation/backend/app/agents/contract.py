"""
Contract Agent — Phase 3.

Tier A: Full implementation with interrupt() for human-in-the-loop.

Inputs: state["site_selection"].ranked_sites, master CTA (loaded at __init__)
Output: state["contract"]: ContractResult

Interrupt pattern (per PHASE3_DESIGN.md §3.2):
  1. Pre-interrupt: process all non-JP sites (idempotent in mock mode)
  2. Yield exception + blocked status FIRST
  3. Call interrupt() — pauses until resolve endpoint resumes
  4. Post-interrupt: apply resolution, yield final result

Japan-absent fallback (per PHASE3_DESIGN.md §5.3):
  If no JP site exists, pick site with highest regulatory_complexity_score.
"""

import json
import uuid
from pathlib import Path
from typing import Any

from langgraph.types import interrupt

from app.agents.base import AgentBase
from app.config import settings, LLMMode
from app.schemas import ContractResult, CTARedline, RankedSite
from app.state.exceptions import (
    CTADeviation,
    CTADiffPayload,
    Exception as ExceptionRecord,
    ExceptionResolution,
)
from app.state.types import ActivationState
from app.utils.time import utcnow_iso

_MOCKS_DIR = Path(__file__).parent.parent / "mocks"
_DATA_DIR = Path(__file__).parent.parent / "data"

_EU_GDPR_COUNTRIES = {"DE", "FR", "IT", "ES", "NL", "BE", "AT", "PT", "PL"}


class ContractAgent(AgentBase):
    agent_name = "contract"

    def __init__(self) -> None:
        self.master_cta = (_DATA_DIR / "master_cta.md").read_text()
        with open(_MOCKS_DIR / "contract_response_template.json") as f:
            self.template = json.load(f)

    def _use_llm(self) -> bool:
        """True when LLM_MODE is fake/cached/live — use LLM for deviations."""
        return settings.llm_mode != LLMMode.MOCK

    async def _get_deviations_for_rules(
        self,
        rules: list,
        country: str,
        llm,
        protocol_context: dict,
    ) -> list[CTADeviation]:
        """Generate CTADeviation list for the given rules.

        In mock mode: uses template JSON (this method is not called — _build_redline handles it).
        In fake/cached/live mode: calls LLM, parses structured response, falls back to templates on failure.
        """
        if not rules:
            return []

        from app.utils.llm_responses import parse_llm_contract_response

        prompt = self._build_llm_prompt(country, rules, protocol_context)
        context = {
            "country": country,
            "protocol_indication": protocol_context.get("protocol_indication", ""),
            "rule_ids": sorted(r.clause_id for r in rules),
        }

        try:
            raw = await llm.complete(prompt=prompt, agent_name="contract", context=context)
            parsed = parse_llm_contract_response(raw)
            if parsed is not None:
                return [CTADeviation(**d.to_cta_deviation_dict()) for d in parsed.deviations]
            print(f"[ContractAgent] LLM returned malformed response for {country}, using templates")
        except Exception as e:
            print(f"[ContractAgent] LLM error for {country}: {type(e).__name__}: {e}")

        return self._template_deviations_for_country(country)

    def _build_llm_prompt(self, country: str, rules: list, protocol_context: dict) -> str:
        rule_descriptions = "\n".join(
            f"- Clause '{r.clause_id}' ({r.clause_title}): {r.legal_basis}. Guidance: {r.guidance}"
            for r in rules
        )
        return f"""You are a clinical trial contract specialist analyzing a Clinical Trial Agreement (CTA) for {country}.

For each of the following clauses, propose a specific redline that adapts the master CTA to {country}'s legal requirements.

Country: {country}
Protocol indication: {protocol_context.get('protocol_indication', 'unknown')}
Protocol phase: {protocol_context.get('protocol_phase', 'III')}

Clauses requiring redlines:
{rule_descriptions}

For each clause, provide:
- The original master CTA text being replaced
- The proposed redline text adapted for {country}
- A brief reasoning citing the legal basis
- Severity rating: MAJOR, MODERATE, or MINOR

Return your response as JSON in this exact format:
{{
  "country": "{country}",
  "deviations": [
    {{
      "clause_id": "...",
      "clause_title": "...",
      "original_text": "...",
      "proposed_text": "...",
      "reasoning": "...",
      "severity": "...",
      "confidence": 0.92
    }}
  ],
  "overall_summary": "Brief overview"
}}

Return ONLY the JSON. No markdown fences, no preamble, no explanation."""

    def _template_deviations_for_country(self, country: str) -> list[CTADeviation]:
        """Fallback: produce template-based deviations for a country."""
        if country in _EU_GDPR_COUNTRIES:
            return [CTADeviation(**d) for d in self.template["deviations"]["EU_GDPR"]]
        return [CTADeviation(**d) for d in self.template["deviations"]["STANDARD"]]

    async def __call__(self, state: ActivationState):
        yield {
            "agent_statuses": {
                "contract": {
                    "state": "running",
                    "progress": 0,
                    "blocked_by_exception_id": None,
                    "started_at": utcnow_iso(),
                    "completed_at": None,
                }
            }
        }

        sites = state["site_selection"].ranked_sites
        exception_sites, trigger = self._select_exception_sites(sites)
        non_exception_sites = [s for s in sites if s.site_id not in {e.site_id for e in exception_sites}]

        self.emit_thought("Reviewing CTA against network template for all sites...")

        # === Pre-interrupt phase ===
        redlines: list[CTARedline] = []

        if self._use_llm():
            from app.utils.contract_rules import get_playbook
            from app.utils.llm_client import get_llm_client
            playbook = get_playbook()
            llm = get_llm_client()
            protocol_context = {
                "protocol_indication": state["site_selection"].therapeutic_area_detected,
                "protocol_phase": "III",
            }
            for s in non_exception_sites:
                auto_rules = playbook.get_auto_approve_rules(s.country)
                deviations = await self._get_deviations_for_rules(
                    auto_rules, s.country, llm, protocol_context
                )
                redlines.append(CTARedline(
                    site_id=s.site_id,
                    site_name=s.name,
                    country=s.country,
                    redline_summary=f"LLM-generated redlines for {s.country} ({len(deviations)} deviations)",
                    deviations=deviations,
                    status="ai_default",
                ))
        else:
            for s in non_exception_sites:
                redlines.append(self._build_redline(s).model_copy(update={"status": "ai_default"}))

        yield {"agent_statuses": {"contract": {"progress": 80}}}

        # === Interrupt boundary ===
        exc_resolved = None
        if exception_sites:
            if self._use_llm():
                from app.utils.contract_rules import get_playbook
                from app.utils.llm_client import get_llm_client
                playbook = get_playbook()
                llm = get_llm_client()
                protocol_context = {
                    "protocol_indication": state["site_selection"].therapeutic_area_detected,
                    "protocol_phase": "III",
                }
                proposed_redlines = []
                for s in exception_sites:
                    esc_rules = playbook.get_escalation_rules(s.country)
                    auto_rules = playbook.get_auto_approve_rules(s.country)
                    all_rules = esc_rules + auto_rules
                    deviations = await self._get_deviations_for_rules(
                        all_rules, s.country, llm, protocol_context
                    )
                    proposed_redlines.append(CTARedline(
                        site_id=s.site_id,
                        site_name=s.name,
                        country=s.country,
                        redline_summary=f"LLM-generated redlines for {s.country} ({len(deviations)} deviations)",
                        deviations=deviations,
                        status="approved",
                    ))
            else:
                proposed_redlines = [self._build_exception_redline(s, trigger) for s in exception_sites]
            exc = self._build_exception(exception_sites, proposed_redlines, state["activation_id"], trigger)

            # 1. Write exception + flip status to blocked FIRST
            yield {
                "exceptions": [exc],
                "agent_statuses": {
                    "contract": {
                        "state": "blocked",
                        "blocked_by_exception_id": exc.exception_id,
                    }
                },
            }

            # 2. THEN call interrupt — pauses here until resolve endpoint resumes.
            # The interrupt value carries the full exception record so _handle_interrupt_event
            # in the router can write it to the in-memory state (LangGraph 1.x Send fan-out
            # only emits the FINAL yield in the stream event; pre-interrupt yields are lost).
            resume_data = interrupt({
                "exception_record": exc.model_dump(mode="json"),
                "blocked_agent": "contract",
                "exception_id": exc.exception_id,
            })
            resolution = ExceptionResolution(**resume_data)

            # Build resolved exception — included in the FINAL yield below so it reaches
            # _process_event via the stream (Send fan-out only emits the last yield).
            exc_resolved = exc.model_copy(
                update={"status": "resolved", "resolution": resolution}
            )

            # === Post-interrupt phase: apply resolution with honest semantics ===
            if resolution.action == "approve":
                for r in proposed_redlines:
                    redlines.append(r.model_copy(update={"status": "approved"}))

            elif resolution.action == "modify":
                deviation_edits: dict[str, str] = resolution.payload.get("deviation_edits", {})
                for redline in proposed_redlines:
                    modified_devs = []
                    edits_for_this: dict[str, str] = {}
                    for dev in redline.deviations:
                        if dev.clause_id in deviation_edits:
                            edited_text = deviation_edits[dev.clause_id]
                            modified_devs.append(dev.model_copy(update={"proposed_text": edited_text}))
                            edits_for_this[dev.clause_id] = edited_text
                        else:
                            modified_devs.append(dev)
                    if edits_for_this:
                        redlines.append(redline.model_copy(update={
                            "status": "modified",
                            "deviations": modified_devs,
                            "operator_modifications": edits_for_this,
                            "redline_summary": (
                                f"{len(edits_for_this)} operator modification(s) applied; "
                                f"{len(redline.deviations) - len(edits_for_this)} AI-proposed deviation(s) accepted"
                            ),
                        }))
                    else:
                        # No edits for this site — treat as approved
                        redlines.append(redline.model_copy(update={"status": "approved"}))

            elif resolution.action == "reject":
                # Sites stay in the program (KPI counts stable) but flagged for manual handling
                for site in exception_sites:
                    redlines.append(CTARedline(
                        site_id=site.site_id,
                        site_name=site.name,
                        country=site.country,
                        redline_summary="REJECTED by operator — manual legal handling required",
                        deviations=[],
                        status="rejected_manual_handling",
                    ))

        # FINAL yield — the only yield that reaches _process_event for Send fan-out nodes.
        # Must include everything that needs to update the in-memory state after resume.
        approved_count, modified_count, rejected_count, outcome_summary = (
            self._compute_outcome_breakdown(redlines)
        )
        final_delta: dict = {
            "contract": ContractResult(
                redlines=redlines,
                total_sites_processed=len(sites),
                sites_with_exceptions=[s.site_id for s in exception_sites],
                sites_approved_count=approved_count,
                sites_modified_count=modified_count,
                sites_rejected_count=rejected_count,
                outcome_summary=outcome_summary,
            ),
            "agent_statuses": {
                "contract": {
                    "state": "done",
                    "progress": 100,
                    "completed_at": utcnow_iso(),
                }
            },
        }
        if exc_resolved is not None:
            final_delta["exceptions"] = [exc_resolved]
        yield final_delta

    def _select_exception_sites(
        self, sites: list[RankedSite]
    ) -> tuple[list[RankedSite], str]:
        """Return (exception_sites, trigger_type). trigger_type: 'japan' or 'fallback'."""
        japan_sites = [s for s in sites if s.country == "JP"]
        if japan_sites:
            return japan_sites, "japan"
        if sites:
            fallback = max(sites, key=lambda s: s.regulatory_complexity_score)
            return [fallback], "fallback"
        return [], "none"

    def _build_redline(self, site: RankedSite) -> CTARedline:
        """Build a minor (non-exception) redline for a standard site."""
        if site.country in _EU_GDPR_COUNTRIES:
            deviations = [
                CTADeviation(**d) for d in self.template["deviations"]["EU_GDPR"]
            ]
            summary = self.template["redline_summaries"]["EU_GDPR"]
        else:
            deviations = [
                CTADeviation(**d) for d in self.template["deviations"]["STANDARD"]
            ]
            summary = self.template["redline_summaries"]["STANDARD"]

        return CTARedline(
            site_id=site.site_id,
            site_name=site.name,
            country=site.country,
            redline_summary=summary,
            deviations=deviations,
            status="ai_default",   # caller may override via model_copy
        )

    def _build_exception_redline(self, site: RankedSite, trigger: str) -> CTARedline:
        """Build the exception-triggering redline (JP or high-complexity fallback)."""
        if trigger == "japan":
            deviations = [CTADeviation(**d) for d in self.template["deviations"]["JP"]]
            summary = self.template["redline_summaries"]["JP"]
        else:
            # Fallback: adapt HIGH_COMPLEXITY template
            deviations = [
                CTADeviation(**d) for d in self.template["deviations"]["HIGH_COMPLEXITY"]
            ]
            summary = (
                f"CTA redline outside playbook — {site.country} regulatory complexity. "
                "Elevated regulatory complexity at this site requires legal SME review before contract execution."
            )

        return CTARedline(
            site_id=site.site_id,
            site_name=site.name,
            country=site.country,
            redline_summary=summary,
            deviations=deviations,
            status="approved",   # placeholder; post-interrupt phase overrides via model_copy
        )

    def _compute_outcome_breakdown(
        self, redlines: list[CTARedline]
    ) -> tuple[int, int, int, str]:
        """Returns (approved_count, modified_count, rejected_count, outcome_summary)."""
        approved = sum(1 for r in redlines if r.status in ("approved", "ai_default"))
        modified = sum(1 for r in redlines if r.status == "modified")
        rejected = sum(1 for r in redlines if r.status == "rejected_manual_handling")
        parts = [f"{approved} redlined"]
        if modified > 0:
            parts.append(f"{modified} with operator modifications")
        if rejected > 0:
            parts.append(f"{rejected} flagged for manual handling")
        return approved, modified, rejected, " · ".join(parts)

    def _dedupe_deviations(self, deviations: list[CTADeviation]) -> list[CTADeviation]:
        """Return deviations with duplicates removed by clause_id (first occurrence wins)."""
        seen: set[str] = set()
        unique: list[CTADeviation] = []
        for d in deviations:
            if d.clause_id not in seen:
                seen.add(d.clause_id)
                unique.append(d)
        return unique

    def _build_redline_text(
        self,
        exception_sites: list[RankedSite],
        proposed_redlines: list[CTARedline],
        trigger: str,
    ) -> str:
        """Build the proposed_redline_text string for the exception payload."""
        if trigger == "japan":
            site_names = ", ".join(s.name for s in exception_sites)
            # All JP sites share the same template — use first redline's summary
            summary = proposed_redlines[0].redline_summary
            return f"**Japan sites** ({site_names}): {summary}"
        else:
            r = proposed_redlines[0]
            return f"**{r.site_name} ({r.country})**: {r.redline_summary}"

    def _build_exception(
        self,
        exception_sites: list[RankedSite],
        proposed_redlines: list[CTARedline],
        activation_id: str,
        trigger: str,
    ) -> ExceptionRecord:
        primary_site = exception_sites[0]
        all_deviations = [d for r in proposed_redlines for d in r.deviations]
        unique_deviations = self._dedupe_deviations(all_deviations)

        if trigger == "japan":
            title = "CTA redline outside playbook — Japan regulatory requirements"
            description = (
                f"Japan site(s) ({', '.join(s.name for s in exception_sites)}) require "
                "3 major CTA deviations that fall outside the standard Avacare template: "
                "subject injury compensation per Japanese Clinical Trial Act Art. 20, "
                "IP rights modifications per Technology Transfer Act, and Japan-governed "
                "dispute resolution. Legal SME review required before execution."
            )
        else:
            title = f"CTA redline outside playbook — {primary_site.country} regulatory complexity"
            description = (
                f"Site {primary_site.name} ({primary_site.country}) has elevated regulatory "
                f"complexity (score: {primary_site.regulatory_complexity_score:.2f}) that requires "
                "legal SME review. CTA deviations exceed standard playbook parameters."
            )

        payload = CTADiffPayload(
            master_cta_text=self.master_cta,
            proposed_redline_text=self._build_redline_text(exception_sites, proposed_redlines, trigger),
            deviations=unique_deviations,
            affected_site_ids=[s.site_id for s in exception_sites],
        )

        # Deterministic ID: same activation always produces same exception ID,
        # which is essential for correct deduplication when LangGraph re-runs
        # the node on resume (interrupt causes a re-execution from scratch).
        exception_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{activation_id}_contract"))
        return ExceptionRecord(
            exception_id=exception_id,
            activation_id=activation_id,
            severity="blocked",
            agent_name="contract",
            title=title,
            description=description,
            site_id=primary_site.site_id,
            raised_at=utcnow_iso(),
            requires_human_input=True,
            resolution_options=["approve", "modify", "reject"],
            suggested_action="Review proposed redlines and approve, request modifications, or reject Japan sites from the program.",
            payload=payload,
            status="pending",
            resolution=None,
        )
