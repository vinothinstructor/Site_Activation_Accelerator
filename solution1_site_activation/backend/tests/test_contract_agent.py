"""
Contract Agent unit tests.

Important: ContractAgent always triggers interrupt() — either for JP sites or via
the fallback (highest regulatory_complexity_score site). Tests that drain the full
generator must run within a LangGraph graph context. Unit tests here verify behavior
up to the interrupt boundary, which is the key design invariant (exception + blocked
status must be yielded BEFORE interrupt() is called).
"""

import inspect
from unittest.mock import patch

import pytest
from app.agents.contract import ContractAgent
from app.schemas import ActivationRequest, SiteSelectionResult
from app.state.exceptions import ExceptionResolution
from app.tests.helpers import make_test_state, make_ranked_site
from app.utils.time import utcnow_iso


# ── Resolution-path test helpers ───────────────────────────────────────────────

def build_state_with_japan_sites(count: int = 3) -> dict:
    """Build test state with `count` JP sites + (14 - count) US sites."""
    jp_sites = [
        make_ranked_site(
            site_id=f"JP_SITE_{i:02d}",
            name=f"Japan Site {i}",
            country="JP",
            rank=i,
            score=95 - i * 2,
        )
        for i in range(1, count + 1)
    ]
    non_jp_count = 14 - count
    us_sites = [
        make_ranked_site(
            site_id=f"US_SITE_{i:02d}",
            name=f"US Site {i}",
            country="US",
            rank=count + i,
            score=80 - i * 2,
        )
        for i in range(1, non_jp_count + 1)
    ]
    sr = SiteSelectionResult(
        ranked_sites=jp_sites + us_sites,
        total_candidates_evaluated=30,
        evaluation_time_ms=3000,
        country_distribution={"JP": count, "US": non_jp_count},
        therapeutic_area_detected="oncology",
    )
    return make_test_state(site_selection=sr)


async def drive_to_interrupt(agent: ContractAgent, state: dict) -> dict:
    """Drive agent to interrupt boundary, return {"exception": ExceptionRecord}."""
    exc_record = None
    async for delta in agent(state):
        if "exceptions" in delta:
            exc_record = delta["exceptions"][0]
        if "agent_statuses" in delta:
            if delta["agent_statuses"].get("contract", {}).get("state") == "blocked":
                break
    return {"exception": exc_record}


async def drive_with_resolution(
    agent: ContractAgent,
    state: dict,
    action: str,
    payload: dict | None = None,
) -> dict:
    """Drive agent through full lifecycle with mocked interrupt returning the given resolution."""
    resolution_data = {
        "action": action,
        "payload": payload or {},
        "resolved_at": utcnow_iso(),
        "resolved_by": "test_user",
    }
    result_contract = None
    with patch("app.agents.contract.interrupt", return_value=resolution_data):
        async for delta in agent(state):
            if "contract" in delta:
                result_contract = delta["contract"]
    return {"contract": result_contract}


@pytest.mark.asyncio
async def test_contract_yields_running_first():
    agent = ContractAgent()
    state = make_test_state(countries=["US", "DE"])
    gen = agent(state)
    first = await gen.__anext__()
    assert first["agent_statuses"]["contract"]["state"] == "running"
    # Do NOT drain the generator — it will hit interrupt() in unit test context


@pytest.mark.asyncio
async def test_contract_raises_exception_for_jp_site():
    """Contract agent must yield exception + blocked BEFORE calling interrupt() for JP sites."""
    agent = ContractAgent()
    state = make_test_state(countries=["US", "JP"])

    exception_raised = False
    blocked = False

    async for delta in agent(state):
        if "exceptions" in delta:
            exception_raised = True
        if "agent_statuses" in delta:
            status = delta["agent_statuses"].get("contract", {})
            if status.get("state") == "blocked":
                blocked = True
                break  # Stop before interrupt() is called

    assert exception_raised, "Agent must yield exception before calling interrupt()"
    assert blocked, "Agent must yield blocked status before calling interrupt()"


@pytest.mark.asyncio
async def test_contract_exception_has_correct_structure_for_jp():
    """JP exception must have severity=blocked and required fields."""
    agent = ContractAgent()
    state = make_test_state(countries=["US", "JP"])

    exc_record = None
    async for delta in agent(state):
        if "exceptions" in delta:
            exc_record = delta["exceptions"][0]
        if "agent_statuses" in delta:
            if delta["agent_statuses"].get("contract", {}).get("state") == "blocked":
                break

    assert exc_record is not None
    assert exc_record.severity == "blocked"
    assert exc_record.agent_name == "contract"
    assert exc_record.requires_human_input is True
    assert exc_record.status == "pending"
    assert len(exc_record.payload.deviations) > 0
    # JP exception should have major deviations
    severities = [d.severity for d in exc_record.payload.deviations]
    assert "major" in severities, f"JP deviations should include major severity; got {severities}"


@pytest.mark.asyncio
async def test_contract_fallback_fires_when_jp_absent():
    """When JP absent, the highest regulatory_complexity site should trigger exception."""
    agent = ContractAgent()
    sites = [
        make_ranked_site("SITE_001", "Low Site", "US", rank=1, score=90, regulatory_complexity_score=0.1),
        make_ranked_site("SITE_002", "High Complex Site", "IT", rank=2, score=80, regulatory_complexity_score=0.9),
        make_ranked_site("SITE_003", "Mid Site", "DE", rank=3, score=75, regulatory_complexity_score=0.3),
    ]
    sr = SiteSelectionResult(
        ranked_sites=sites,
        total_candidates_evaluated=10,
        evaluation_time_ms=2000,
        country_distribution={"US": 1, "IT": 1, "DE": 1},
        therapeutic_area_detected="oncology",
    )
    state = make_test_state(site_selection=sr)

    exception_raised = False
    blocked_site_id = None

    async for delta in agent(state):
        if "exceptions" in delta:
            exception_raised = True
            exc = delta["exceptions"][0]
            blocked_site_id = exc.site_id
        if "agent_statuses" in delta:
            status = delta["agent_statuses"].get("contract", {})
            if status.get("state") == "blocked":
                break

    assert exception_raised, "Fallback must trigger exception for non-JP high-complexity site"
    assert blocked_site_id == "SITE_002", f"Expected SITE_002 (highest complexity), got {blocked_site_id}"


@pytest.mark.asyncio
async def test_contract_blocked_status_has_exception_id():
    """The blocked status must carry blocked_by_exception_id matching the raised exception."""
    agent = ContractAgent()
    state = make_test_state(countries=["US", "JP"])

    raised_exception_id = None
    blocked_by_id = None

    async for delta in agent(state):
        if "exceptions" in delta:
            raised_exception_id = delta["exceptions"][0].exception_id
        if "agent_statuses" in delta:
            status = delta["agent_statuses"].get("contract", {})
            if status.get("state") == "blocked":
                blocked_by_id = status.get("blocked_by_exception_id")
                break

    assert raised_exception_id is not None
    assert blocked_by_id == raised_exception_id, (
        f"blocked_by_exception_id ({blocked_by_id}) must match the raised exception ({raised_exception_id})"
    )


@pytest.mark.asyncio
async def test_contract_approve_marks_affected_sites_as_approved():
    """Approve: all 14 redlines present; JP sites have status='approved'."""
    agent = ContractAgent()
    state = build_state_with_japan_sites(count=3)
    final = await drive_with_resolution(agent, state, action="approve")

    contract = final["contract"]
    assert len(contract.redlines) == 14
    assert contract.sites_approved_count == 14
    assert contract.sites_modified_count == 0
    assert contract.sites_rejected_count == 0

    jp_redlines = [r for r in contract.redlines if r.country == "JP"]
    assert len(jp_redlines) == 3
    assert all(r.status == "approved" for r in jp_redlines)
    assert "14 redlined" in contract.outcome_summary


@pytest.mark.asyncio
async def test_contract_reject_flags_japan_sites_for_manual_handling():
    """Reject: 11 US sites approved (ai_default), 3 JP sites flagged for manual handling."""
    agent = ContractAgent()
    state = build_state_with_japan_sites(count=3)
    final = await drive_with_resolution(agent, state, action="reject")

    contract = final["contract"]
    assert len(contract.redlines) == 14
    assert contract.sites_approved_count == 11
    assert contract.sites_rejected_count == 3
    assert contract.sites_modified_count == 0
    assert "manual handling" in contract.outcome_summary.lower()

    jp_redlines = [r for r in contract.redlines if r.country == "JP"]
    assert all(r.status == "rejected_manual_handling" for r in jp_redlines)
    assert all(len(r.deviations) == 0 for r in jp_redlines)


@pytest.mark.asyncio
async def test_contract_modify_applies_partial_edits():
    """Modify with edits for 1 clause: JP redlines marked 'modified'; edited text applied."""
    agent = ContractAgent()
    state = build_state_with_japan_sites(count=3)

    # Collect the exception to learn clause_ids before driving to resolution
    interrupt_event = await drive_to_interrupt(agent, state)
    deviation = interrupt_event["exception"].payload.deviations[0]
    edited_clause_id = deviation.clause_id
    edited_text = "OPERATOR EDIT: Modified clause text for testing"

    final = await drive_with_resolution(
        agent,
        state,
        action="modify",
        payload={"deviation_edits": {edited_clause_id: edited_text}},
    )

    contract = final["contract"]
    assert contract.sites_modified_count == 3    # all 3 JP sites get the edit
    assert contract.sites_approved_count == 11   # 11 US sites (ai_default counts as approved)
    assert contract.sites_rejected_count == 0
    assert "operator modifications" in contract.outcome_summary

    jp_redlines = [r for r in contract.redlines if r.country == "JP"]
    for redline in jp_redlines:
        assert redline.status == "modified"
        assert edited_clause_id in redline.operator_modifications
        edited_dev = next(d for d in redline.deviations if d.clause_id == edited_clause_id)
        assert edited_dev.proposed_text == edited_text


@pytest.mark.asyncio
async def test_contract_exception_deviations_are_deduplicated():
    """3 JP sites with identical clause templates must yield 3 unique deviations, not 9."""
    agent = ContractAgent()
    sites = [
        make_ranked_site(f"JP_SITE_{i}", f"Japan Site {i}", "JP", rank=i, score=90 - i * 5)
        for i in range(1, 4)
    ]
    sr = SiteSelectionResult(
        ranked_sites=sites,
        total_candidates_evaluated=10,
        evaluation_time_ms=2000,
        country_distribution={"JP": 3},
        therapeutic_area_detected="oncology",
    )
    state = make_test_state(site_selection=sr)

    exc_record = None
    async for delta in agent(state):
        if "exceptions" in delta:
            exc_record = delta["exceptions"][0]
        if "agent_statuses" in delta:
            if delta["agent_statuses"].get("contract", {}).get("state") == "blocked":
                break

    assert exc_record is not None
    deviations = exc_record.payload.deviations
    clause_ids = [d.clause_id for d in deviations]
    assert len(clause_ids) == len(set(clause_ids)), f"Duplicate clause_ids found: {clause_ids}"
    assert len(exc_record.payload.affected_site_ids) == 3, "All 3 JP sites should remain in affected_site_ids"


@pytest.mark.asyncio
async def test_contract_is_async_generator():
    agent = ContractAgent()
    assert inspect.isasyncgenfunction(agent.__call__)
