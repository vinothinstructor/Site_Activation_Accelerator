import inspect

import pytest
from app.agents.irb import IRBAgent
from app.tests.helpers import make_test_state, run_agent_to_completion


@pytest.mark.asyncio
async def test_irb_yields_running_first():
    agent = IRBAgent()
    state = make_test_state(countries=["US"])
    gen = agent(state)
    first = await gen.__anext__()
    assert first["agent_statuses"]["irb"]["state"] == "running"
    async for _ in gen:
        pass


@pytest.mark.asyncio
async def test_irb_yields_done_at_end():
    agent = IRBAgent()
    state = make_test_state(countries=["US"])
    final = await run_agent_to_completion(agent, state)
    assert final["agent_statuses"]["irb"]["state"] == "done"


@pytest.mark.asyncio
async def test_irb_result_validates():
    agent = IRBAgent()
    state = make_test_state(countries=["US", "DE", "JP"])
    final = await run_agent_to_completion(agent, state)
    result = final["irb"]
    assert result is not None
    assert len(result.country_icf_statuses) > 0
    assert isinstance(result.summary, str)


@pytest.mark.asyncio
async def test_irb_japan_is_pending():
    """Japan ICF should be pending (most complex localization requirement)."""
    agent = IRBAgent()
    state = make_test_state(countries=["US", "JP"])
    final = await run_agent_to_completion(agent, state)
    result = final["irb"]
    jp = next((s for s in result.country_icf_statuses if s.country == "JP"), None)
    assert jp is not None, "JP must have ICF status"
    assert jp.icf_status == "pending", f"Expected JP to be pending, got {jp.icf_status}"
    assert "Japanese" in jp.localizations, "JP must include Japanese localization"


@pytest.mark.asyncio
async def test_irb_is_async_generator():
    agent = IRBAgent()
    assert inspect.isasyncgenfunction(agent.__call__)
