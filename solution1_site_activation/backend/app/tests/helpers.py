"""Test helpers shared across agent unit tests."""

from app.schemas import (
    ActivationRequest,
    RankedSite,
    SiteSelectionResult,
)
from app.state.types import ActivationState, agent_statuses_reducer, exceptions_reducer
from app.utils.time import utcnow_iso


def make_ranked_site(
    site_id: str = "SITE_001",
    name: str = "Test Hospital",
    country: str = "US",
    city: str = "Boston",
    rank: int = 1,
    score: int = 85,
    avg_screen_failure_rate: float = 0.2,
    regulatory_complexity_score: float = 0.2,
    avacare_network_member: bool = True,
    past_trial_count: int = 30,
) -> RankedSite:
    return RankedSite(
        site_id=site_id,
        name=name,
        country=country,
        city=city,
        principal_investigator="Dr. Test PI",
        therapeutic_areas=["oncology"],
        past_trial_count=past_trial_count,
        avg_enrollment_performance=0.85,
        avg_screen_failure_rate=avg_screen_failure_rate,
        regulatory_complexity_score=regulatory_complexity_score,
        avacare_network_member=avacare_network_member,
        rank=rank,
        score=score,
        reasoning="Test reasoning",
    )


def make_site_selection_result(countries: list[str] | None = None) -> SiteSelectionResult:
    if countries is None:
        countries = ["US", "DE", "JP"]
    sites = []
    rank = 1
    for i, country in enumerate(countries * 3):
        if rank > 14:
            break
        sites.append(
            make_ranked_site(
                site_id=f"SITE_{i + 1:03d}",
                name=f"Hospital {i + 1}",
                country=country,
                city="City",
                rank=rank,
                score=90 - rank,
                regulatory_complexity_score=0.7 if country == "JP" else 0.2,
            )
        )
        rank += 1

    return SiteSelectionResult(
        ranked_sites=sites,
        total_candidates_evaluated=len(sites) * 3,
        evaluation_time_ms=3000,
        country_distribution={c: 3 for c in set(countries)},
        therapeutic_area_detected="oncology",
    )


def make_test_state(
    request: ActivationRequest | None = None,
    site_selection: SiteSelectionResult | None = None,
    countries: list[str] | None = None,
) -> dict:
    if request is None:
        request = ActivationRequest(
            protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
            target_countries=countries or ["US", "DE", "JP"],
        )
    if site_selection is None:
        site_selection = make_site_selection_result(
            countries or request.target_countries
        )
    return {
        "activation_id": "test-activation-id",
        "request": request,
        "version": 0,
        "site_selection": site_selection,
        "feasibility": None,
        "contract": None,
        "budget": None,
        "regulatory": None,
        "irb": None,
        "agent_statuses": {
            name: {
                "state": "queued",
                "progress": None,
                "blocked_by_exception_id": None,
                "started_at": None,
                "completed_at": None,
            }
            for name in ("site_selection", "feasibility", "contract", "budget", "regulatory", "irb")
        },
        "exceptions": [],
        "kpis": {
            "days_saved": 0,
            "cost_saved_usd": 0,
            "completion_pct": 0,
            "exceptions_count": 0,
            "last_recomputed_at": utcnow_iso(),
        },
    }


async def run_agent_to_completion(agent, state: dict) -> dict:
    """Drive an async generator agent to completion and return final merged state."""
    final = dict(state)
    async for delta in agent(state):
        for key, value in delta.items():
            if key == "agent_statuses":
                final["agent_statuses"] = agent_statuses_reducer(
                    final.get("agent_statuses", {}), value
                )
            elif key == "exceptions":
                final["exceptions"] = exceptions_reducer(
                    final.get("exceptions", []), value
                )
            else:
                final[key] = value
    return final
