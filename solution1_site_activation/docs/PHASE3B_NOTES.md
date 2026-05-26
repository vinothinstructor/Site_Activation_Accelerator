# Phase 3b: WebSocket Streaming — Architecture Notes & Decisions

## What Phase 3b Delivers

Real-time WebSocket streaming on top of the Phase 3a REST backend:

1. **ActivationManager** — replaces the plain `app.state.activations` dict with a structured `ActivationContext` per activation (owns state, status, queue, broadcaster, and task handle).
2. **Broadcaster** — wraps `_merge_delta()` with a before/after state snapshot diff; derives typed WebSocket events from mutations and pushes them onto the per-activation `asyncio.Queue`.
3. **ThoughtCoalescer** — buffers token chunks from `self.emit_thought()` and flushes on whitespace boundaries or every 50 ms.
4. **`_thought_emitter` contextvar** — wires agent thought emissions to the per-activation queue without any global state.
5. **`/ws/activations/{id}` WebSocket endpoint** — drains the queue to connected clients; sends server pings every 15 s; handles client heartbeats.
6. **Cost calibration** — procedure base costs raised ×6.8 to bring `budget_savings` into the $1.4M–$1.8M target range.

Verified outputs per `verify_phase3b.sh`:
- All 7 required event types observed: `agent_status_changed`, `agent_completed`, `exception_raised`, `exception_resolved`, `kpis_updated`, `activation_completed`, `ping`
- `activation_completed` fires exactly once
- No frontend changes (Phase 3c)

---

## Deviations from PHASE3_DESIGN.md §4

### 1. `verify_phase3b.sh` uses Python instead of websocat

The spec called for `websocat` as the CLI WebSocket client. On macOS (Darwin 24.5.0), websocat 1.14.1 produces `Invalid argument (os error 22)` when connecting to a locally-bound WebSocket — a known platform-specific incompatibility.

**Decision**: the verification script uses Python's `websockets` library (already proven to work in this environment). The script auto-detects the venv's Python binary to ensure the correct `websockets` version is used.

### 2. Single `Broadcaster` instance per `run_activation_task` / `_resume_graph` call

The spec diagram showed the broadcaster as part of `ActivationContext`. We instantiate `Broadcaster(ctx=ctx)` at the top of each `run_activation_task` and `_resume_graph` call rather than attaching it to the context. This keeps the broadcaster stateless between calls (only `ctx.activation_completed_emitted` needs to survive across calls, and that lives on the context). Both calls share the same `ActivationContext`, so the `activation_completed_emitted` flag correctly prevents double-fire across resume.

### 3. `_make_thought_emit_fn` extracted as helper

Rather than inlining the emit closure and coalescer dict inside `run_activation_task`, these are extracted to `_make_thought_emit_fn(ctx)` so `_resume_graph` can use identical wiring. This avoids code duplication without adding a new class.

---

## Broadcaster Snapshot/Diff Strategy

`_snapshot_for_diff(state)` takes a shallow copy of the state before each `_merge_delta` call. The depth choices are deliberate:

| Field | Copy depth | Rationale |
|---|---|---|
| `agent_statuses` | `copy.deepcopy` | Dict-of-dicts of primitives; mutations happen at the leaf level so a shallow copy would see post-merge values on both sides of the diff |
| `exceptions` | `list(...)` (shallow) | Pydantic models are treated as immutable for diff purposes; we compare by `exception_id` and `status` fields, not by reference. A new list prevents the broadcaster from seeing a mutated list on the prev side |
| `kpis` | `dict(...)` (shallow) | KPIs are a flat dict of primitives; one level deep is sufficient |
| Result fields (`site_selection`, `feasibility`, …) | Reference copy (None-or-object) | We only need to know whether a field transitioned from `None` to a result; once set, result objects are never mutated |

**False-negative risk**: if a result object were mutated in-place after assignment, the broadcaster would not detect the change. This doesn't happen in Phase 3a/3b because agents assign whole new Pydantic instances and never mutate existing ones.

---

## WebSocket Reconnection Behavior

Phase 3b uses a **single producer, single consumer** queue per activation. The queue is owned by `ActivationContext` and survives WebSocket reconnects.

**What happens on reconnect:**
- The queue retains unread events from before the disconnect (up to `maxsize=500`)
- A reconnecting client will receive the backlog of queued events in order
- Events are not replayed from the beginning of the activation — only unread events in the queue are delivered
- If the queue overflowed during the disconnect (>500 events), the oldest events were dropped by the broadcaster's overflow handler

**Implication for Phase 3c**: the frontend should call `GET /activations/{id}/state` on reconnect to get a full state snapshot, then use subsequent WebSocket events for incremental updates. The `version` field in state and in each event enables the client to detect gaps.

---

## Known Rough Edges (to address in Phase 3c or later)

1. **No event replay on reconnect** — the queue is not persisted. A client that misses events during a disconnect must re-sync via `GET /activations/{id}/state`. Phase 3c should implement snapshot-on-connect.

2. **Single-client queue** — if two browser tabs connect to the same activation, they compete for events (queue items are consumed once). Phase 6 will add fan-out via a pub/sub layer.

3. **Queue not flushed on completion** — events queued after `activation_completed` persist until a client consumes them or the process restarts. No expiry mechanism exists yet.

4. **No backpressure on thought chunks** — the coalescer pushes directly to the queue. A verbose agent could fill the queue with `agent_thought_chunk` events, displacing state events. The overflow handler drops the oldest event, which could be an important state event. Phase 6 should separate thought and state queues or add per-type rate limiting.

5. **`_resume_graph` creates a second broadcaster** — after exception resolution, `_resume_graph` creates a fresh `Broadcaster(ctx=ctx)`. The `activation_completed_emitted` flag on `ctx` correctly prevents double-fire. However, if future code adds broadcaster-local state, it won't persist across the resume. Document and test this if broadcaster gains state in a future phase.

---

## Mock Mode Compatibility

All WebSocket streaming works in `LLM_MODE=mock` (the default). No Azure credentials are required. The `BudgetAgent` and other agents call `self.emit_thought()` via mock LLM streaming, producing `agent_thought_chunk` events on the queue. The coalescer flushes these correctly.

Verified: `verify_phase3b.sh` captures 33 `agent_thought_chunk` events per run in mock mode.

---

## File Map

| File | Purpose |
|---|---|
| `app/streaming/__init__.py` | Package marker |
| `app/streaming/manager.py` | `ActivationContext` dataclass + `ActivationManager` |
| `app/streaming/broadcaster.py` | State-diff → typed WebSocket events |
| `app/streaming/coalescer.py` | `ThoughtCoalescer`: buffer + flush on whitespace/timeout |
| `app/routers/streams.py` | `/ws/activations/{id}` WebSocket endpoint |
| `app/routers/activations.py` | Updated to use `ActivationContext`, broadcaster, contextvar |
| `app/main.py` | Updated lifespan: `ActivationManager` + `streams_router` |
| `scripts/generate_benchmarks.py` | Base costs ×6.8 for correct savings calibration |
| `scripts/verify_phase3b.sh` | End-to-end WebSocket smoke test (Python WS client) |
| `tests/test_broadcaster.py` | 8 unit tests for Broadcaster event-diff logic |
| `tests/test_coalescer.py` | 5 unit tests for ThoughtCoalescer |
