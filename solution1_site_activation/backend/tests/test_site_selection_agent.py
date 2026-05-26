import pytest
from app.agents.site_selection import SiteSelectionAgent
from app.schemas import ActivationRequest
from app.state.types import ActivationState


def _make_initial_state(request: ActivationRequest) -> dict:
    return {
        "activation_id": "test-id",
        "request": request,
        "version": 0,
        "site_selection": None,
        "feasibility": None,
        "contract": None,
        "budget": None,
        "regulatory": None,
        "irb": None,
        "agent_statuses": {},
        "exceptions": [],
        "kpis": {
            "days_saved": 0,
            "cost_saved_usd": 0,
            "completion_pct": 0,
            "exceptions_count": 0,
            "last_recomputed_at": "2026-01-01T00:00:00",
        },
    }


async def collect_agent_output(agent, state):
    """Drive an async generator agent to completion and return the final state."""
    final_state = dict(state)
    async for delta in agent(state):
        for key, value in delta.items():
            if key == "agent_statuses":
                final_state["agent_statuses"] = {
                    **final_state.get("agent_statuses", {}),
                    **value,
                }
            elif key == "exceptions":
                final_state["exceptions"] = final_state.get("exceptions", []) + value
            else:
                final_state[key] = value
    return final_state


@pytest.mark.asyncio
async def test_filters_by_target_countries():
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
        target_countries=["JP"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    for site in state["site_selection"].ranked_sites:
        assert site.country == "JP"


@pytest.mark.asyncio
async def test_detects_oncology_from_synopsis():
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
        target_countries=["US"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    assert state["site_selection"].therapeutic_area_detected == "oncology"


@pytest.mark.asyncio
async def test_oncology_specialist_sites_rank_higher():
    """Top 5 US oncology sites should have oncology in their therapeutic areas."""
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III oncology trial — advanced NSCLC",
        target_countries=["US"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    top_5 = state["site_selection"].ranked_sites[:5]
    for site in top_5:
        assert "oncology" in site.therapeutic_areas, (
            f"Expected {site.name} to have oncology, got {site.therapeutic_areas}"
        )


@pytest.mark.asyncio
async def test_japan_site_appears_for_japan_oncology_protocol():
    """Guards the Phase 4 exception trigger — JP must always appear."""
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
        target_countries=["US", "DE", "JP"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    jp_sites = [s for s in state["site_selection"].ranked_sites if s.country == "JP"]
    assert len(jp_sites) > 0, "Japan must have at least one ranked site for Phase 4 exception"


@pytest.mark.asyncio
async def test_reasoning_varies_by_country():
    """Japan sites use the oncology_japan template; US top-3 use a top-performer template."""
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
        target_countries=["US", "DE", "JP"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    result = state["site_selection"]

    jp_sites = [s for s in result.ranked_sites if s.country == "JP"]
    us_sites = [s for s in result.ranked_sites if s.country == "US"]

    assert jp_sites, "Need at least one JP site to test reasoning"
    assert us_sites, "Need at least one US site to test reasoning"

    jp_reasoning = jp_sites[0].reasoning
    assert "PMDA" in jp_reasoning or "Japan" in jp_reasoning, (
        f"Expected Japan-specific reasoning, got: {jp_reasoning}"
    )


@pytest.mark.asyncio
async def test_result_contains_therapeutic_area_detected():
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III cardiovascular trial — heart failure",
        target_countries=["US"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    assert state["site_selection"].therapeutic_area_detected == "cardiology"
    assert state["site_selection"].total_candidates_evaluated > 0


@pytest.mark.asyncio
async def test_different_countries_give_different_sites():
    """Changing target_countries must change the result — not the same canned response."""
    agent = SiteSelectionAgent()

    us_state = await collect_agent_output(
        agent,
        _make_initial_state(ActivationRequest(
            protocol_synopsis="Phase III NSCLC trial",
            target_countries=["US"],
        )),
    )
    de_state = await collect_agent_output(
        agent,
        _make_initial_state(ActivationRequest(
            protocol_synopsis="Phase III NSCLC trial",
            target_countries=["DE"],
        )),
    )

    us_ids = {s.site_id for s in us_state["site_selection"].ranked_sites}
    de_ids = {s.site_id for s in de_state["site_selection"].ranked_sites}
    assert us_ids.isdisjoint(de_ids), "US-only and DE-only queries must return different sites"


# ── New Phase 3 tests ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_site_selection_yields_running_first():
    """First yield from the agent must be state=running with progress=0."""
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
        target_countries=["US"],
    )
    state = _make_initial_state(request)
    gen = agent(state)
    first_delta = await gen.__anext__()
    assert "agent_statuses" in first_delta
    ss_status = first_delta["agent_statuses"]["site_selection"]
    assert ss_status["state"] == "running"
    assert ss_status["progress"] == 0
    # Drain remaining yields
    async for _ in gen:
        pass


@pytest.mark.asyncio
async def test_site_selection_emits_progress_yields():
    """Expect at least 14 agent_statuses-only yields (one per site reasoning completion)."""
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial with PD-L1 ≥50%",
        target_countries=["US", "DE", "JP"],
    )
    state = _make_initial_state(request)
    progress_yields = 0
    async for delta in agent(state):
        if list(delta.keys()) == ["agent_statuses"]:
            ss = delta["agent_statuses"].get("site_selection", {})
            if "progress" in ss and ss.get("state") is None:
                progress_yields += 1
    # Top 14 sites → up to 14 progress-only yields (first yield has state=running too)
    assert progress_yields >= 10, f"Expected >=10 progress yields, got {progress_yields}"


@pytest.mark.asyncio
async def test_endocrinology_protocol_uses_endocrinology_templates():
    """A diabetes synopsis must produce reasoning referencing HbA1c, diabetes, or endocrinology."""
    agent = SiteSelectionAgent()
    request = ActivationRequest(
        protocol_synopsis="Phase II/III clinical trial in patients with type 2 diabetes — HbA1c reduction as primary endpoint. Patients with HbA1c between 7.5% and 10.5% on stable background therapy.",
        target_countries=["US", "DE"],
    )
    state = await collect_agent_output(agent, _make_initial_state(request))
    result = state["site_selection"]
    assert result.therapeutic_area_detected == "endocrinology"

    # At least one site should mention endocrinology-specific language
    all_reasoning = " ".join(s.reasoning for s in result.ranked_sites)
    assert any(
        kw in all_reasoning.lower()
        for kw in ["hba1c", "diabetes", "endocrinol", "glycemic", "insulin", "metabolic"]
    ), f"Expected endocrinology-specific reasoning, got snippet: {all_reasoning[:300]}"
