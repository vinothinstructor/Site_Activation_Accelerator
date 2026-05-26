"""
Feasibility Agent — Phase 3.

Inputs: state["site_selection"].ranked_sites, state["request"].protocol_synopsis
Output: state["feasibility"]: FeasibilityResult

Computes risk flags deterministically from site data; streams a LLM-generated
summary via mock template.
"""

import asyncio
from typing import Literal

from app.agents.base import AgentBase
from app.schemas import FeasibilityResult, FeasibilityRiskFlag, RankedSite
from app.state.types import ActivationState
from app.utils.llm_client import get_llm_client
from app.utils.time import utcnow_iso


class FeasibilityAgent(AgentBase):
    agent_name = "feasibility"

    def __init__(self) -> None:
        self.llm = get_llm_client()

    async def __call__(self, state: ActivationState):
        yield {
            "agent_statuses": {
                "feasibility": {
                    "state": "running",
                    "progress": None,
                    "blocked_by_exception_id": None,
                    "started_at": utcnow_iso(),
                    "completed_at": None,
                }
            }
        }

        site_selection = state["site_selection"]
        ranked_sites = site_selection.ranked_sites
        therapeutic_area = site_selection.therapeutic_area_detected

        self.emit_thought(
            f"Assessing feasibility across {len(ranked_sites)} sites for {therapeutic_area} indication..."
        )

        summary_parts: list[str] = []
        async for chunk in self.llm.stream(
            prompt="Generate feasibility summary",
            mock_file="feasibility_response_template.json",
            mock_context={
                "therapeutic_area": therapeutic_area,
                "site_count": len(ranked_sites),
            },
            latency_seconds=2.5,
        ):
            self.emit_thought(chunk)
            summary_parts.append(chunk)

        summary = "".join(summary_parts).strip()

        risk_flags = self._compute_risk_flags(ranked_sites)

        result = FeasibilityResult(
            summary=summary,
            risk_flags=risk_flags,
            overall_feasibility=self._overall_feasibility(risk_flags),
        )

        yield {
            "feasibility": result,
            "agent_statuses": {
                "feasibility": {
                    "state": "done",
                    "progress": 100,
                    "completed_at": utcnow_iso(),
                }
            },
        }

    def _compute_risk_flags(self, sites: list[RankedSite]) -> list[FeasibilityRiskFlag]:
        flags: list[FeasibilityRiskFlag] = []

        # Rule: high screen failure rate
        for site in sites:
            if site.avg_screen_failure_rate > 0.4:
                flags.append(
                    FeasibilityRiskFlag(
                        site_id=site.site_id,
                        risk_type="indication_yield",
                        severity="high" if site.avg_screen_failure_rate > 0.55 else "medium",
                        note=(
                            f"Screen failure rate of {site.avg_screen_failure_rate:.0%} is above "
                            f"the 40% threshold. Pre-screening via standing patient register recommended."
                        ),
                    )
                )

        # Rule: same-city competition (>=2 sites in same city)
        city_counts: dict[str, int] = {}
        for site in sites:
            city_key = f"{site.city},{site.country}"
            city_counts[city_key] = city_counts.get(city_key, 0) + 1
        competitive_cities = {k for k, v in city_counts.items() if v >= 2}
        for site in sites:
            city_key = f"{site.city},{site.country}"
            if city_key in competitive_cities:
                flags.append(
                    FeasibilityRiskFlag(
                        site_id=site.site_id,
                        risk_type="competition",
                        severity="medium",
                        note=(
                            f"{site.city} has multiple selected sites — patient pool competition "
                            f"may slow enrollment."
                        ),
                    )
                )
                competitive_cities.discard(city_key)  # flag only once per city pair

        # Rule: low past trial count
        for site in sites:
            if site.past_trial_count < 5:
                flags.append(
                    FeasibilityRiskFlag(
                        site_id=site.site_id,
                        risk_type="enrollment",
                        severity="low",
                        note=(
                            f"Site has only {site.past_trial_count} prior trials. "
                            f"Operational readiness should be confirmed at SIV."
                        ),
                    )
                )

        # Sort by severity descending, cap at 2
        severity_order = {"high": 2, "medium": 1, "low": 0}
        flags.sort(key=lambda f: severity_order[f.severity], reverse=True)
        return flags[:2]

    def _overall_feasibility(
        self, flags: list[FeasibilityRiskFlag]
    ) -> Literal["high", "moderate", "low"]:
        if any(f.severity == "high" for f in flags):
            return "low"
        if any(f.severity == "medium" for f in flags):
            return "moderate"
        return "high"
