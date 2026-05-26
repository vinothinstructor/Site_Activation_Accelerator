import inspect

import pytest
from app.agents.feasibility import FeasibilityAgent
from app.schemas import ActivationRequest, SiteSelectionResult
from app.tests.helpers import make_test_state, run_agent_to_completion, make_ranked_site


@pytest.mark.asyncio
async def test_feasibility_yields_running_first():
    agent = FeasibilityAgent()
    state = make_test_state(ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial", target_countries=["US"]))
    gen = agent(state)
    first = await gen.__anext__()
    assert first["agent_statuses"]["feasibility"]["state"] == "running"
    async for _ in gen:
        pass


@pytest.mark.asyncio
async def test_feasibility_yields_done_at_end():
    agent = FeasibilityAgent()
    state = make_test_state(ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial", target_countries=["US"]))
    final = await run_agent_to_completion(agent, state)
    assert final["agent_statuses"]["feasibility"]["state"] == "done"


@pytest.mark.asyncio
async def test_feasibility_result_validates():
    agent = FeasibilityAgent()
    state = make_test_state(ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial", target_countries=["US"]))
    final = await run_agent_to_completion(agent, state)
    result = final["feasibility"]
    assert result is not None
    assert result.overall_feasibility in ("high", "moderate", "low")
    assert isinstance(result.summary, str) and len(result.summary) > 0


@pytest.mark.asyncio
async def test_feasibility_caps_risk_flags_at_2():
    agent = FeasibilityAgent()
    state = make_test_state(ActivationRequest(
        protocol_synopsis="Phase III NSCLC trial", target_countries=["US", "DE", "JP", "BR"]))
    final = await run_agent_to_completion(agent, state)
    result = final["feasibility"]
    assert len(result.risk_flags) <= 2, f"Expected ≤2 flags, got {len(result.risk_flags)}"


@pytest.mark.asyncio
async def test_feasibility_is_async_generator():
    agent = FeasibilityAgent()
    assert inspect.isasyncgenfunction(agent.__call__)
