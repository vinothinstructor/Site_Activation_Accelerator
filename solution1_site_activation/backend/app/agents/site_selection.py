"""
Site Selection Agent — Phase 3 upgrade.

Pipeline stages (same as Phase 2):
  1. Filter sites by target countries (deterministic Python)
  2. Detect therapeutic area from protocol synopsis (keyword matching)
  3. Score each candidate (deterministic weighted formula)
  4. Take top 14 by score
  5. Generate per-site reasoning with asyncio.as_completed (14 progress yields)
  6. Build country distribution summary

Phase 3 changes from Phase 2:
  - Inherits AgentBase, set agent_name = "site_selection"
  - run() replaced by __call__() returning an async generator
  - asyncio.gather() replaced by asyncio.as_completed() for per-site progress yields
  - emit_thought() called at start (no-op in Phase 3a, wired in Phase 3b)
"""

import asyncio

from app.agents.base import AgentBase
from app.schemas import ActivationRequest, RankedSite, Site, SiteSelectionResult
from app.state.types import ActivationState
from app.utils.data_loader import load_sites
from app.utils.llm_client import get_llm_client
from app.utils.time import utcnow_iso

_THERAPEUTIC_AREA_KEYWORDS: dict[str, list[str]] = {
    "oncology": ["nsclc", "lung cancer", "oncol", "tumor", "pd-l1", "cancer", "leukemia", "lymphoma"],
    "endocrinology": ["diabetes", "hba1c", "insulin", "thyroid", "endocrin"],
    "cardiology": ["cardiac", "cardiovascular", "heart failure", "coronary", "atrial"],
    "neurology": ["alzheimer", "parkinson", "multiple sclerosis", "neurol", "epilepsy", "stroke"],
    "immunology": ["autoimmune", "rheumatoid", "lupus", "immunol", "crohn"],
    "infectious_disease": ["hiv", "hepatitis", "tuberculosis", "malaria", "infectious"],
}


class SiteSelectionAgent(AgentBase):
    agent_name = "site_selection"

    def __init__(self) -> None:
        self.llm = get_llm_client()
        self.all_sites: list[Site] = [Site(**s) for s in load_sites()]

    async def __call__(self, state: ActivationState):
        yield {
            "agent_statuses": {
                "site_selection": {
                    "state": "running",
                    "progress": 0,
                    "blocked_by_exception_id": None,
                    "started_at": utcnow_iso(),
                    "completed_at": None,
                }
            }
        }

        self.emit_thought("Querying Avacare network for sites with experience in target indication...")

        request = state["request"]
        candidates = self._filter_by_country(request.target_countries)
        therapeutic_area = self._detect_therapeutic_area(request.protocol_synopsis)
        scored = self._score_candidates(candidates, therapeutic_area)
        top_14 = self._select_with_diversity(scored, request.target_countries)

        ranked: list[RankedSite | None] = [None] * len(top_14)
        tasks = {
            asyncio.create_task(
                self._reason_for_site(
                    site, score, rank + 1, request.protocol_synopsis, therapeutic_area
                )
            ): rank
            for rank, (site, score) in enumerate(top_14)
        }

        completed = 0
        for coro in asyncio.as_completed(tasks):
            ranked_site = await coro
            ranked[ranked_site.rank - 1] = ranked_site
            completed += 1
            yield {
                "agent_statuses": {
                    "site_selection": {
                        "progress": int(completed / len(top_14) * 100)
                    }
                }
            }

        final_ranked = [r for r in ranked if r is not None]
        country_dist = self._build_country_distribution(final_ranked)

        yield {
            "site_selection": SiteSelectionResult(
                ranked_sites=final_ranked,
                total_candidates_evaluated=len(candidates),
                evaluation_time_ms=22000,
                country_distribution=country_dist,
                therapeutic_area_detected=therapeutic_area,
            ),
            "agent_statuses": {
                "site_selection": {
                    "state": "done",
                    "progress": 100,
                    "completed_at": utcnow_iso(),
                }
            },
        }

    def _filter_by_country(self, target_countries: list[str]) -> list[Site]:
        return [s for s in self.all_sites if s.country in target_countries]

    def _detect_therapeutic_area(self, synopsis: str) -> str:
        synopsis_lower = synopsis.lower()
        for area, keywords in _THERAPEUTIC_AREA_KEYWORDS.items():
            if any(kw in synopsis_lower for kw in keywords):
                return area
        return "general"

    def _score_candidates(
        self,
        candidates: list[Site],
        therapeutic_area: str,
    ) -> list[tuple[Site, float]]:
        scored: list[tuple[Site, float]] = []
        for site in candidates:
            ta_match = 40.0 if therapeutic_area in site.therapeutic_areas else 0.0
            enrollment_score = site.avg_enrollment_performance * 25.0
            screen_score = (1.0 - site.avg_screen_failure_rate) * 15.0
            regulatory_score = (1.0 - site.regulatory_complexity_score) * 10.0
            avacare_bonus = 10.0 if site.avacare_network_member else 0.0
            total = ta_match + enrollment_score + screen_score + regulatory_score + avacare_bonus
            scored.append((site, total))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    async def _reason_for_site(
        self,
        site: Site,
        score: float,
        rank: int,
        synopsis: str,
        therapeutic_area: str,
    ) -> RankedSite:
        prompt = self._build_reasoning_prompt(site, synopsis, therapeutic_area)
        reasoning = await self.llm.complete(
            prompt=prompt,
            mock_file="site_reasoning_template.json",
            mock_context={
                "site": {
                    **site.model_dump(),
                    "avg_enrollment_performance_pct": f"{site.avg_enrollment_performance:.0%}",
                    "avg_screen_failure_rate_pct": f"{site.avg_screen_failure_rate:.0%}",
                },
                "rank": rank,
                "score": score,
                "therapeutic_area": therapeutic_area,
            },
            latency_seconds=0.2,
        )
        return RankedSite(
            **site.model_dump(),
            rank=rank,
            score=int(score),
            reasoning=reasoning,
        )

    def _build_reasoning_prompt(
        self,
        site: Site,
        synopsis: str,
        therapeutic_area: str,
    ) -> str:
        return f"""You are evaluating a clinical trial site for the following protocol:

THERAPEUTIC AREA: {therapeutic_area}
PROTOCOL SYNOPSIS: {synopsis[:500]}...

SITE PROFILE:
- Name: {site.name}
- Location: {site.city}, {site.country}
- Principal Investigator: {site.principal_investigator}
- Therapeutic areas of expertise: {', '.join(site.therapeutic_areas)}
- Past trial count: {site.past_trial_count}
- Average enrollment performance: {site.avg_enrollment_performance:.0%}
- Average screen failure rate: {site.avg_screen_failure_rate:.0%}
- Avacare network member: {site.avacare_network_member}

Write 2-3 sentences explaining why this site is a strong candidate.
Reference specific site attributes. Sound like an experienced clinical operations analyst.
"""

    def _select_with_diversity(
        self,
        scored: list[tuple[Site, float]],
        target_countries: list[str],
        target_count: int = 14,
    ) -> list[tuple[Site, float]]:
        """Two-phase selection guaranteeing at least one site per target country.

        Phase 1: pick the highest-scoring site from each target country.
        Phase 2: fill remaining slots with the next-highest-scoring sites globally.
        Re-sort by score so rank 1 is always the highest-scoring site overall.
        Mirrors real CRO practice: every country gets geographic representation
        before remaining slots are awarded on pure score.
        """
        selected: list[tuple[Site, float]] = []
        selected_ids: set[str] = set()
        seen_countries: set[str] = set()

        # Phase 1: one best site per target country
        for site, score in scored:
            if len(selected) >= target_count:
                break
            if site.country in target_countries and site.country not in seen_countries:
                selected.append((site, score))
                selected_ids.add(site.site_id)
                seen_countries.add(site.country)

        # Phase 2: fill remaining slots with the next-best sites globally
        for site, score in scored:
            if len(selected) >= target_count:
                break
            if site.site_id not in selected_ids:
                selected.append((site, score))
                selected_ids.add(site.site_id)

        # Re-sort by score so rank 1 = highest score regardless of selection phase
        selected.sort(key=lambda x: x[1], reverse=True)
        return selected

    def _build_country_distribution(self, ranked: list[RankedSite]) -> dict[str, int]:
        dist: dict[str, int] = {}
        for site in ranked:
            dist[site.country] = dist.get(site.country, 0) + 1
        return dist
