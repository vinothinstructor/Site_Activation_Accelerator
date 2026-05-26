from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from app.schemas import (
    ActivationRequest,
    BudgetResult,
    ContractResult,
    FeasibilityResult,
    IRBResult,
    RegulatoryResult,
    SiteSelectionResult,
)
from app.state.exceptions import Exception as ExceptionRecord


class AgentStatus(TypedDict):
    state: Literal["queued", "running", "blocked", "done"]
    progress: int | None
    blocked_by_exception_id: str | None
    started_at: str | None
    completed_at: str | None


class KPIs(TypedDict):
    days_saved: int
    cost_saved_usd: int
    completion_pct: int
    exceptions_count: int
    last_recomputed_at: str


def agent_statuses_reducer(
    current: dict[str, AgentStatus],
    update: dict[str, AgentStatus],
) -> dict[str, AgentStatus]:
    """Per-key merge: agent yields a partial status update; we merge fields."""
    result = {**current}
    for agent_name, partial in update.items():
        result[agent_name] = {**result.get(agent_name, {}), **partial}
    return result


def exceptions_reducer(
    current: list[ExceptionRecord],
    update: list[ExceptionRecord],
) -> list[ExceptionRecord]:
    """Dedupe by exception_id; merge fields on conflict (new wins)."""
    result = list(current)
    for new_exc in update:
        idx = next(
            (i for i, e in enumerate(result) if e.exception_id == new_exc.exception_id),
            None,
        )
        if idx is not None:
            result[idx] = result[idx].model_copy(
                update=new_exc.model_dump(exclude_unset=True)
            )
        else:
            result.append(new_exc)
    return result


class ActivationState(TypedDict):
    activation_id: str
    request: ActivationRequest
    version: int

    site_selection: SiteSelectionResult | None
    feasibility: FeasibilityResult | None
    contract: ContractResult | None
    budget: BudgetResult | None
    regulatory: RegulatoryResult | None
    irb: IRBResult | None

    agent_statuses: Annotated[dict[str, AgentStatus], agent_statuses_reducer]
    exceptions: Annotated[list[ExceptionRecord], exceptions_reducer]

    kpis: KPIs
