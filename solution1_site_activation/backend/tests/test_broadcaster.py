"""Unit tests for the Broadcaster event-diff logic (Task 3)."""
import asyncio
import pytest
from unittest.mock import MagicMock

from app.streaming.broadcaster import Broadcaster
from app.streaming.manager import ActivationContext
from app.state.exceptions import CTADiffPayload, Exception as ExceptionRecord, ExceptionResolution
from app.utils.time import utcnow_iso

_DUMMY_PAYLOAD = CTADiffPayload(
    master_cta_text="master",
    proposed_redline_text="proposed",
    deviations=[],
    affected_site_ids=["site-001"],
)


def _make_ctx(maxsize: int = 500) -> ActivationContext:
    return ActivationContext(
        activation_id="test-id",
        state={},
        queue=asyncio.Queue(maxsize=maxsize),
    )


def _make_exception(exc_id: str = "exc-1", status: str = "pending") -> ExceptionRecord:
    return ExceptionRecord(
        exception_id=exc_id,
        activation_id="test-id",
        severity="blocked",
        agent_name="contract",
        title="Test exception",
        description="desc",
        site_id="site-001",
        raised_at=utcnow_iso(),
        requires_human_input=True,
        resolution_options=["approve", "reject"],
        suggested_action="review",
        payload=_DUMMY_PAYLOAD,
        status=status,
        resolution=None,
    )


def _base_agent_statuses(state: str = "queued") -> dict:
    return {
        name: {"state": state, "progress": None, "blocked_by_exception_id": None,
               "started_at": None, "completed_at": None}
        for name in ("site_selection", "feasibility", "contract", "budget", "regulatory", "irb")
    }


def _drain_queue(ctx: ActivationContext) -> list[dict]:
    events = []
    while not ctx.queue.empty():
        events.append(ctx.queue.get_nowait())
    return events


# --- exception_raised ---

def test_delta_to_events_emits_exception_raised():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    exc = _make_exception("exc-1", "pending")
    prev = {"version": 1, "exceptions": [], "agent_statuses": _base_agent_statuses(),
            "kpis": {}, "site_selection": None, "feasibility": None,
            "contract": None, "budget": None, "regulatory": None, "irb": None}
    new = dict(prev, version=2, exceptions=[exc])
    bc.broadcast_state_diff(prev, new)
    events = _drain_queue(ctx)
    types = [e["type"] for e in events]
    assert "exception_raised" in types


# --- exception_resolved ---

def test_delta_to_events_emits_exception_resolved_on_status_change():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    exc_pending = _make_exception("exc-1", "pending")
    exc_resolved = _make_exception("exc-1", "resolved")
    prev = {"version": 1, "exceptions": [exc_pending], "agent_statuses": _base_agent_statuses(),
            "kpis": {}, "site_selection": None, "feasibility": None,
            "contract": None, "budget": None, "regulatory": None, "irb": None}
    new = dict(prev, version=2, exceptions=[exc_resolved])
    bc.broadcast_state_diff(prev, new)
    events = _drain_queue(ctx)
    types = [e["type"] for e in events]
    assert "exception_resolved" in types
    assert "exception_raised" not in types


# --- agent_status_changed ---

def test_delta_to_events_emits_agent_status_changed_for_progress_update():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    prev_statuses = _base_agent_statuses("queued")
    new_statuses = dict(prev_statuses)
    new_statuses["site_selection"] = {"state": "running", "progress": 50,
                                       "blocked_by_exception_id": None,
                                       "started_at": utcnow_iso(), "completed_at": None}
    base = {"version": 1, "exceptions": [], "kpis": {}, "site_selection": None,
            "feasibility": None, "contract": None, "budget": None, "regulatory": None, "irb": None}
    prev = dict(base, agent_statuses=prev_statuses)
    new = dict(base, version=2, agent_statuses=new_statuses)
    bc.broadcast_state_diff(prev, new)
    events = _drain_queue(ctx)
    types = [e["type"] for e in events]
    assert "agent_status_changed" in types
    status_changed = [e for e in events if e["type"] == "agent_status_changed"]
    assert any(e["agent"] == "site_selection" for e in status_changed)


# --- agent_completed ---

def test_delta_to_events_emits_agent_completed_when_result_appears():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    prev_statuses = _base_agent_statuses("running")
    new_statuses = dict(prev_statuses)
    new_statuses["budget"] = {"state": "done", "progress": 100,
                              "blocked_by_exception_id": None,
                              "started_at": utcnow_iso(), "completed_at": utcnow_iso()}

    mock_result = MagicMock()
    mock_result.model_dump = lambda mode=None: {"savings": 1234}

    base = {"version": 1, "exceptions": [], "kpis": {},
            "site_selection": None, "feasibility": None,
            "contract": None, "regulatory": None, "irb": None}
    prev = dict(base, agent_statuses=prev_statuses, budget=None)
    new = dict(base, version=2, agent_statuses=new_statuses, budget=mock_result)
    bc.broadcast_state_diff(prev, new)
    events = _drain_queue(ctx)
    types = [e["type"] for e in events]
    assert "agent_completed" in types
    completed_event = next(e for e in events if e["type"] == "agent_completed")
    assert completed_event["agent"] == "budget"
    assert completed_event["result"] == {"savings": 1234}


# --- kpis_updated ---

def test_delta_to_events_emits_kpis_updated_when_kpis_change():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    base = {"version": 1, "exceptions": [], "agent_statuses": _base_agent_statuses(),
            "site_selection": None, "feasibility": None,
            "contract": None, "budget": None, "regulatory": None, "irb": None}
    prev = dict(base, kpis={"completion_pct": 0, "cost_saved_usd": 0})
    new = dict(base, version=2, kpis={"completion_pct": 16, "cost_saved_usd": 0})
    bc.broadcast_state_diff(prev, new)
    events = _drain_queue(ctx)
    types = [e["type"] for e in events]
    assert "kpis_updated" in types


# --- activation_completed single-fire ---

def _all_done_statuses() -> dict:
    return {
        name: {"state": "done", "progress": 100, "blocked_by_exception_id": None,
               "started_at": utcnow_iso(), "completed_at": utcnow_iso()}
        for name in ("site_selection", "feasibility", "contract", "budget", "regulatory", "irb")
    }


def test_activation_completed_fires_exactly_once():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    base = {"exceptions": [], "kpis": {}, "site_selection": None, "feasibility": None,
            "contract": None, "budget": None, "regulatory": None, "irb": None}
    done_statuses = _all_done_statuses()
    prev = dict(base, version=1, agent_statuses=_base_agent_statuses("running"))
    new = dict(base, version=2, agent_statuses=done_statuses)

    bc.broadcast_state_diff(prev, new)
    events1 = _drain_queue(ctx)

    # Call again (simulating another state update after completion)
    bc.broadcast_state_diff(new, dict(new, version=3))
    events2 = _drain_queue(ctx)

    completed_in_1 = [e for e in events1 if e["type"] == "activation_completed"]
    completed_in_2 = [e for e in events2 if e["type"] == "activation_completed"]
    assert len(completed_in_1) == 1
    assert len(completed_in_2) == 0
    assert ctx.activation_completed_emitted is True


def test_activation_completed_requires_all_six_agents_done():
    ctx = _make_ctx()
    bc = Broadcaster(ctx=ctx)
    # Only 5 agents done, one still running
    partial_statuses = _all_done_statuses()
    partial_statuses["irb"] = {"state": "running", "progress": 50,
                                "blocked_by_exception_id": None,
                                "started_at": utcnow_iso(), "completed_at": None}
    base = {"exceptions": [], "kpis": {}, "site_selection": None, "feasibility": None,
            "contract": None, "budget": None, "regulatory": None, "irb": None}
    prev = dict(base, version=1, agent_statuses=_base_agent_statuses("queued"))
    new = dict(base, version=2, agent_statuses=partial_statuses)
    bc.broadcast_state_diff(prev, new)
    events = _drain_queue(ctx)
    types = [e["type"] for e in events]
    assert "activation_completed" not in types


# --- queue overflow ---

def test_queue_drops_oldest_when_full():
    ctx = _make_ctx(maxsize=2)
    bc = Broadcaster(ctx=ctx)
    # Fill the queue manually
    ctx.queue.put_nowait({"type": "old_event_1"})
    ctx.queue.put_nowait({"type": "old_event_2"})
    # Queue is full; enqueue should drop oldest and push new
    bc._enqueue({"type": "new_event"})
    events = _drain_queue(ctx)
    assert len(events) == 2
    assert events[-1]["type"] == "new_event"
    # old_event_1 was dropped
    assert events[0]["type"] == "old_event_2"
