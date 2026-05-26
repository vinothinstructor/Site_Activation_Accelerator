import asyncio
import copy
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from langgraph.types import Command

from app.agents.base import _thought_emitter
from app.schemas import ActivationRequest
from app.state.exceptions import Exception as ExceptionRecord, ExceptionResolution
from app.state.lifecycle import recompute_kpis
from app.state.types import ActivationState, agent_statuses_reducer, exceptions_reducer
from app.streaming.broadcaster import Broadcaster
from app.streaming.coalescer import ThoughtCoalescer
from app.streaming.manager import ActivationContext
from app.utils.time import utcnow_iso

router = APIRouter(prefix="/activations", tags=["activations"])


def build_initial_state(activation_id: str, request: ActivationRequest) -> ActivationState:
    return {
        "activation_id": activation_id,
        "request": request,
        "version": 0,
        "site_selection": None,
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


def _snapshot_for_diff(state: dict) -> dict:
    """Shallow copy of fields needed for diff. Deep copies mutable sub-dicts."""
    return {
        "version": state.get("version", 0),
        "agent_statuses": copy.deepcopy(state.get("agent_statuses", {})),
        "exceptions": list(state.get("exceptions", [])),
        "kpis": dict(state.get("kpis", {})),
        "site_selection": state.get("site_selection"),
        "feasibility":    state.get("feasibility"),
        "contract":       state.get("contract"),
        "budget":         state.get("budget"),
        "regulatory":     state.get("regulatory"),
        "irb":            state.get("irb"),
    }


def _merge_delta(state: dict, delta: dict, broadcaster: Broadcaster | None = None) -> None:
    """Apply reducer logic to merge a node delta into the in-memory state dict."""
    prev_snapshot = _snapshot_for_diff(state) if broadcaster else None

    for key, value in delta.items():
        if key == "agent_statuses":
            state["agent_statuses"] = agent_statuses_reducer(
                state.get("agent_statuses", {}), value
            )
        elif key == "exceptions":
            state["exceptions"] = exceptions_reducer(
                state.get("exceptions", []), value
            )
        else:
            state[key] = value

    state["version"] = state.get("version", 0) + 1
    state["kpis"] = recompute_kpis(state)
    state["kpis"]["last_recomputed_at"] = utcnow_iso()

    if broadcaster and prev_snapshot is not None:
        broadcaster.broadcast_state_diff(prev_snapshot, state)


_SKIP_NODE_KEYS = frozenset({"__metadata__"})


def _handle_interrupt_event(
    interrupt_events: tuple,
    ctx: ActivationContext,
    broadcaster: Broadcaster | None = None,
) -> None:
    """Extract exception data from interrupt value and write to in-memory state."""
    for interrupt_obj in interrupt_events:
        value = getattr(interrupt_obj, "value", interrupt_obj)
        if not isinstance(value, dict) or "exception_record" not in value:
            continue
        exc = ExceptionRecord(**value["exception_record"])
        _merge_delta(ctx.state, {
            "exceptions": [exc],
            "agent_statuses": {
                value.get("blocked_agent", "contract"): {
                    "state": "blocked",
                    "blocked_by_exception_id": value.get("exception_id", exc.exception_id),
                }
            },
        }, broadcaster)


def _process_event(
    event: dict,
    ctx: ActivationContext,
    broadcaster: Broadcaster | None = None,
) -> None:
    """Merge a single graph event into the in-memory state."""
    for node_name, node_delta in event.items():
        if node_name in _SKIP_NODE_KEYS:
            continue
        if node_name == "__interrupt__":
            _handle_interrupt_event(node_delta, ctx, broadcaster)
            continue
        if isinstance(node_delta, dict):
            _merge_delta(ctx.state, node_delta, broadcaster)


def _make_thought_emit_fn(ctx: ActivationContext):
    """Return an emit closure that coalesces and queues agent_thought_chunk events."""
    coalescers: dict[str, ThoughtCoalescer] = {}

    def raw_emit(agent_name: str, coalesced_chunk: str):
        try:
            ctx.queue.put_nowait({
                "type": "agent_thought_chunk",
                "agent": agent_name,
                "chunk": coalesced_chunk,
            })
        except asyncio.QueueFull:
            try:
                ctx.queue.get_nowait()
                ctx.queue.put_nowait({
                    "type": "agent_thought_chunk",
                    "agent": agent_name,
                    "chunk": coalesced_chunk,
                })
            except asyncio.QueueEmpty:
                pass

    def emit(agent_name: str, chunk: str):
        if agent_name not in coalescers:
            coalescers[agent_name] = ThoughtCoalescer(agent_name, raw_emit)
        coalescers[agent_name].push(chunk)

    return emit, coalescers


async def run_activation_task(
    graph,
    ctx: ActivationContext,
) -> None:
    """Drive the graph to completion, updating the in-memory state on each delta."""
    broadcaster = Broadcaster(ctx=ctx)
    emit, coalescers = _make_thought_emit_fn(ctx)
    token = _thought_emitter.set(emit)
    config = {"configurable": {"thread_id": ctx.activation_id}}
    try:
        async for event in graph.astream(ctx.state, config=config, stream_mode="updates"):
            _process_event(event, ctx, broadcaster)

        for coalescer in coalescers.values():
            coalescer.flush_final()

        pending_exceptions = [
            e for e in ctx.state.get("exceptions", []) if e.status == "pending"
        ]
        if not pending_exceptions:
            ctx.status = "completed"
    except Exception as exc:
        ctx.status = "error"
        ctx.error = str(exc)
    finally:
        _thought_emitter.reset(token)


async def _resume_graph(
    graph,
    config: dict,
    resolution: ExceptionResolution,
    ctx: ActivationContext,
) -> None:
    broadcaster = Broadcaster(ctx=ctx)
    emit, coalescers = _make_thought_emit_fn(ctx)
    token = _thought_emitter.set(emit)
    try:
        async for event in graph.astream(
            Command(resume=resolution.model_dump()),
            config=config,
            stream_mode="updates",
        ):
            _process_event(event, ctx, broadcaster)

        for coalescer in coalescers.values():
            coalescer.flush_final()

        ctx.status = "completed"
    except Exception as exc:
        ctx.status = "error"
        ctx.error = str(exc)
    finally:
        _thought_emitter.reset(token)


@router.post("")
async def create_activation(req: ActivationRequest, request: Request):
    activation_id = str(uuid.uuid4())
    initial = build_initial_state(activation_id, req)

    manager = request.app.state.activations
    ctx = manager.create(activation_id, initial)

    task = asyncio.create_task(
        run_activation_task(request.app.state.graph, ctx)
    )
    ctx.task = task

    return {
        "activation_id": activation_id,
        "ws_url": f"/ws/activations/{activation_id}",
    }


@router.get("/{activation_id}/state")
async def get_state(activation_id: str, request: Request):
    ctx = request.app.state.activations.get(activation_id)
    if ctx is None:
        raise HTTPException(status_code=404, detail="Activation not found")

    serializable = _serialize_state(ctx.state)
    result = {
        "state": serializable,
        "version": ctx.state.get("version", 0),
        "status": ctx.status,
    }
    if ctx.error:
        result["error"] = ctx.error
    return result


@router.post("/{activation_id}/exceptions/{exception_id}/resolve")
async def resolve_exception(
    activation_id: str,
    exception_id: str,
    body: dict,
    request: Request,
):
    ctx = request.app.state.activations.get(activation_id)
    if ctx is None:
        raise HTTPException(status_code=404, detail="Activation not found")

    exc = next(
        (e for e in ctx.state["exceptions"] if e.exception_id == exception_id),
        None,
    )
    if exc is None:
        raise HTTPException(status_code=404, detail="Exception not found")

    if exc.status != "pending":
        return {
            "status": "already_resolved",
            "exception_id": exception_id,
            "resolution": exc.resolution.model_dump() if exc.resolution else None,
        }

    resolution = ExceptionResolution(
        action=body["action"],
        payload=body.get("payload", {}),
        resolved_at=utcnow_iso(),
        resolved_by="demo_user",
    )

    graph = request.app.state.graph
    config = {"configurable": {"thread_id": activation_id}}
    asyncio.create_task(
        _resume_graph(graph, config, resolution, ctx)
    )

    return {
        "status": "resumed",
        "exception_id": exception_id,
        "resolution": resolution.model_dump(),
    }


@router.get("/{activation_id}/package")
async def download_package(activation_id: str, request: Request):
    ctx = request.app.state.activations.get(activation_id)
    if ctx is None:
        raise HTTPException(status_code=404, detail="Activation not found")
    if ctx.status != "completed":
        raise HTTPException(status_code=409, detail="Activation not yet complete")

    from app.documents.package import build_activation_package
    zip_bytes = build_activation_package(ctx.state)

    filename = f"activation_{activation_id[:8]}.zip"
    return StreamingResponse(
        iter([zip_bytes]),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/demo-protocol", include_in_schema=False)
async def get_demo_protocol():
    path = Path(__file__).parent.parent / "data" / "demo_protocol.md"
    return {"text": path.read_text()}


def _serialize_state(state: dict) -> dict:
    """Recursively serialize Pydantic models in the state dict for JSON output."""
    result = {}
    for key, value in state.items():
        if hasattr(value, "model_dump"):
            result[key] = value.model_dump()
        elif isinstance(value, list):
            result[key] = [
                item.model_dump() if hasattr(item, "model_dump") else item
                for item in value
            ]
        elif isinstance(value, dict):
            result[key] = value
        else:
            result[key] = value
    return result
