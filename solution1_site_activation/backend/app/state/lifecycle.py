from app.state.types import ActivationState, KPIs
from app.utils.time import utcnow_iso


def recompute_kpis(state: ActivationState) -> KPIs:
    statuses = state.get("agent_statuses", {})
    done_count = sum(1 for s in statuses.values() if s.get("state") == "done")
    total = 6
    completion_pct = int(done_count / total * 100)

    days_saved = int(completion_pct / 100 * 142)

    budget = state.get("budget")
    cost_saved_usd = 0
    if budget is not None:
        cost_saved_usd = int(budget.savings_vs_baseline_usd)

    exceptions = state.get("exceptions", [])
    exceptions_count = sum(1 for e in exceptions if e.status != "resolved")

    return KPIs(
        days_saved=days_saved,
        cost_saved_usd=cost_saved_usd,
        completion_pct=completion_pct,
        exceptions_count=exceptions_count,
        last_recomputed_at=utcnow_iso(),
    )


async def post_step_hook(state: ActivationState) -> ActivationState:
    state["version"] += 1
    state["kpis"] = recompute_kpis(state)
    return state
