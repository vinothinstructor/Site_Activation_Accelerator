# Phase 3a: Architecture Notes & LangGraph Discoveries

## What Phase 3a Delivers

Backend-only: LangGraph supervisor graph, six async-generator agents, human-in-the-loop exception flow, mock LLM data, and a curl-verifiable end-to-end script. No WebSocket streaming (Phase 3b), no frontend changes (Phase 3c).

Verified output on each run:
- `completion_pct = 100`
- `sites_selected = 14`
- `exception_status = resolved`
- `budget_savings ≈ $3.6M` (within $1M–$5M range)

---

## LangGraph 1.x Behavioral Discoveries

These findings are not in the LangGraph 1.x docs and required empirical testing to uncover. They deviate from the design assumptions in PHASE3_DESIGN.md.

### 1. Generator nodes in a `Send` fan-out: only the LAST yield appears in stream events

**Design assumption**: each `yield` from an async generator node produces a separate `stream_mode="updates"` event.

**Actual behavior**: when a node is invoked via `Send` (parallel fan-out), only the *final* yield is emitted as a stream update event. All intermediate yields are discarded — they do not appear in the stream and are not stored in the MemorySaver checkpoint.

**Consequence**: the ContractAgent's intermediate yields (running status, blocked status, exception record) are lost. Only the terminal `yield {...final_result...}` reaches `_process_event`.

**Fix**: structure the ContractAgent so the exception resolution is included in the single final yield. The `_handle_interrupt_event` function in the router handles the blocked/exception state using data extracted from the interrupt value (see §3 below).

### 2. Pre-interrupt yields are not stored in the MemorySaver checkpoint

When `interrupt()` is called inside a generator node, the yields that occurred *before* the interrupt are not persisted to the MemorySaver checkpoint. `graph.aget_state(config).values` shows the pre-node state (e.g., `contract = "queued"` and `exceptions = []`).

This means you cannot rely on `aget_state` to observe in-flight node state. The router's in-memory `activations` dict (populated from stream events) is the source of truth during Phase 3a polling.

### 3. Only the `__interrupt__` event is emitted when a node hits interrupt()

The full stream event sequence for a fan-out graph with one interrupting node:
```
{"site_selection": delta}          # completes normally
{"__interrupt__": (Interrupt(...),)} # contract hits interrupt()
{"regulatory": delta}              # completes normally (after interrupt)
{"feasibility": delta}             # completes normally
{"budget": delta}                  # completes normally
```

No `{"contract": ...}` event is emitted on the first stream. The blocked status and exception record must be extracted from `event["__interrupt__"][0].value`.

**Fix**: `ContractAgent` passes the full `ExceptionRecord` as the interrupt value via `interrupt({"exception_record": exc.model_dump(mode="json"), ...})`. The router's `_handle_interrupt_event` reconstructs the model and writes it to the in-memory state.

### 4. On resume, the node re-executes from scratch

`Command(resume=value)` does NOT resume a suspended coroutine frame. LangGraph re-runs the node function from the beginning. When the node reaches `interrupt(...)` again, instead of raising, it returns `value`. Pre-interrupt code runs twice.

**Consequence**: exception IDs generated with `uuid.uuid4()` would differ between first and resume runs, breaking `exceptions_reducer` deduplication.

**Fix**: `ContractAgent._build_exception` uses `uuid.uuid5(uuid.NAMESPACE_DNS, f"{activation_id}_contract")` for deterministic exception IDs.

---

## Architecture Decisions

### post_step_hook: not a native LangGraph hook

PHASE3_DESIGN.md §3.3 called for a post-step hook to increment the version counter and recompute KPIs after each node. LangGraph 1.x has no general-purpose post-step hook for arbitrary nodes.

**Decision**: implement `_merge_delta()` in the router (`activations.py`). Every stream event is processed through `_merge_delta`, which applies state reducers, increments `state["version"]`, and calls `recompute_kpis(state)`. This is functionally equivalent and keeps the KPI logic centralized.

### In-memory state store vs. checkpointer

The `GET /activations/{id}/state` endpoint reads from `app.state.activations` (an in-memory dict populated by `_process_event`), not from `graph.aget_state()`. This is intentional:

- The MemorySaver checkpointer's canonical state lags behind during node execution (it reflects the last committed checkpoint, not in-flight intermediate state).
- The in-memory dict is updated on every stream event, giving real-time polling visibility.
- Phase 3b will add WebSocket broadcasting from this same source.

### Fan-out topology change (deviation from PHASE3_DESIGN.md)

PHASE3_DESIGN.md described IRB as running after ALL four parallel agents finish. This is implemented correctly via:
```
site_selection → [feasibility, contract, budget, regulatory] (parallel via Send)
              → irb (implicit join: all four must complete)
              → END
```

After the ContractAgent resumes and completes, LangGraph sees that all four Send branches are done and triggers IRB automatically. The resume stream therefore emits events for contract (fresh run) and irb (fresh run), while feasibility/budget/regulatory are replayed from the checkpoint as `{"node": delta, "__metadata__": {"cached": True}}` events.

---

## File Map

| File | Purpose |
|---|---|
| `app/graph.py` | LangGraph supervisor: StateGraph, Send fan-out, MemorySaver |
| `app/state/types.py` | `ActivationState` TypedDict, `agent_statuses_reducer`, `exceptions_reducer` |
| `app/state/exceptions.py` | `ExceptionRecord`, `CTADiffPayload`, `ExceptionResolution` Pydantic models |
| `app/state/lifecycle.py` | `recompute_kpis()` |
| `app/routers/activations.py` | REST router: `_merge_delta`, `_handle_interrupt_event`, `_process_event` |
| `app/agents/contract.py` | ContractAgent with deterministic exception IDs and interrupt flow |
| `scripts/verify_phase3a.sh` | End-to-end smoke test (curl-based) |
