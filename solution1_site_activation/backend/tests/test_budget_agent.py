import inspect

import pytest
from app.agents.budget import BudgetAgent
from app.schemas import ActivationRequest
from app.tests.helpers import make_test_state, run_agent_to_completion


@pytest.mark.asyncio
async def test_budget_yields_running_first():
    agent = BudgetAgent()
    state = make_test_state(countries=["US"])
    gen = agent(state)
    first = await gen.__anext__()
    assert first["agent_statuses"]["budget"]["state"] == "running"
    async for _ in gen:
        pass


@pytest.mark.asyncio
async def test_budget_yields_done_at_end():
    agent = BudgetAgent()
    state = make_test_state(countries=["US"])
    final = await run_agent_to_completion(agent, state)
    assert final["agent_statuses"]["budget"]["state"] == "done"


@pytest.mark.asyncio
async def test_budget_result_validates():
    agent = BudgetAgent()
    state = make_test_state(countries=["US", "DE"])
    final = await run_agent_to_completion(agent, state)
    result = final["budget"]
    assert result is not None
    assert result.total_program_cost_usd > 0
    assert result.cro_baseline_cost_usd > 0
    assert len(result.site_budgets) > 0


@pytest.mark.asyncio
async def test_budget_savings_are_positive():
    """CRO baseline should exceed program cost for oncology 14-site program."""
    agent = BudgetAgent()
    state = make_test_state(countries=["US", "DE", "JP"])
    final = await run_agent_to_completion(agent, state)
    result = final["budget"]
    assert result.savings_vs_baseline_usd > 0, (
        f"Expected positive savings; total={result.total_program_cost_usd:.0f}, "
        f"baseline={result.cro_baseline_cost_usd:.0f}"
    )


@pytest.mark.asyncio
async def test_budget_is_async_generator():
    agent = BudgetAgent()
    assert inspect.isasyncgenfunction(agent.__call__)
