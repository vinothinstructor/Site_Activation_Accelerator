import inspect

import pytest
from app.agents.regulatory import RegulatoryAgent
from app.tests.helpers import make_test_state, run_agent_to_completion


@pytest.mark.asyncio
async def test_regulatory_yields_running_first():
    agent = RegulatoryAgent()
    state = make_test_state(countries=["US"])
    gen = agent(state)
    first = await gen.__anext__()
    assert first["agent_statuses"]["regulatory"]["state"] == "running"
    async for _ in gen:
        pass


@pytest.mark.asyncio
async def test_regulatory_yields_done_at_end():
    agent = RegulatoryAgent()
    state = make_test_state(countries=["US"])
    final = await run_agent_to_completion(agent, state)
    assert final["agent_statuses"]["regulatory"]["state"] == "done"


@pytest.mark.asyncio
async def test_regulatory_result_validates():
    agent = RegulatoryAgent()
    state = make_test_state(countries=["US", "DE", "JP"])
    final = await run_agent_to_completion(agent, state)
    result = final["regulatory"]
    assert result is not None
    assert result.total_countries > 0
    assert len(result.country_statuses) == result.total_countries


@pytest.mark.asyncio
async def test_regulatory_japan_is_amber():
    """Japan must appear as amber in regulatory status."""
    agent = RegulatoryAgent()
    state = make_test_state(countries=["US", "JP"])
    final = await run_agent_to_completion(agent, state)
    result = final["regulatory"]
    jp_status = next((cs for cs in result.country_statuses if cs.country == "JP"), None)
    assert jp_status is not None, "JP must have a regulatory status"
    assert jp_status.overall_status == "amber", f"Expected JP to be amber, got {jp_status.overall_status}"


@pytest.mark.asyncio
async def test_regulatory_is_async_generator():
    agent = RegulatoryAgent()
    assert inspect.isasyncgenfunction(agent.__call__)
