"""
Budget Agent — Phase 3.

Tier A: Full implementation with deterministic per-site budgeting.

Inputs: state["site_selection"].ranked_sites, grant_plan_benchmarks.yaml, cro_baseline.yaml
Output: state["budget"]: BudgetResult

Each site budget is computed by:
  1. Looking up procedure costs for the site's country from grant_plan_benchmarks.yaml
  2. Applying small ±5% jitter per site_id (seed-deterministic)
  3. Summing to site total
  4. Computing variance from benchmark median

Program savings = CRO baseline total - program total.
"""

import asyncio
import hashlib
import random
from pathlib import Path
from typing import Any

import yaml

from app.agents.base import AgentBase
from app.schemas import BudgetResult, ProcedureCost, RankedSite, SiteBudget
from app.state.types import ActivationState
from app.utils.llm_client import get_llm_client
from app.utils.time import utcnow_iso

_DATA_DIR = Path(__file__).parent.parent / "data"

# Phase III oncology procedure profile (procedure_id → quantity per site)
_ONCOLOGY_PROCEDURE_PROFILE: dict[str, int] = {
    "PROC_001": 1,   # Screening visit
    "PROC_002": 1,   # Baseline assessment
    "PROC_003": 3,   # Baseline lab panel (screening + 2 follow-ups)
    "PROC_004": 2,   # Baseline imaging (baseline + first response)
    "PROC_005": 1,   # Biomarker analysis
    "PROC_006": 1,   # Infusion — cycle 1 day 1
    "PROC_007": 5,   # Infusion — subsequent cycles
    "PROC_009": 6,   # On-treatment safety visits
    "PROC_010": 6,   # On-treatment lab panels
    "PROC_011": 3,   # Response assessment imaging
    "PROC_012": 2,   # ECG
    "PROC_013": 4,   # ECOG assessment
    "PROC_014": 4,   # Patient-reported outcomes
    "PROC_016": 1,   # End-of-treatment visit
    "PROC_017": 1,   # End-of-treatment lab
}


class BudgetAgent(AgentBase):
    agent_name = "budget"

    def __init__(self) -> None:
        self.llm = get_llm_client()
        with open(_DATA_DIR / "grant_plan_benchmarks.yaml") as f:
            data = yaml.safe_load(f)
        # Index: (procedure_id, country) → benchmark entry
        self.benchmarks: dict[tuple[str, str], dict[str, Any]] = {}
        for entry in data["benchmarks"]:
            key = (entry["procedure_id"], entry["country"])
            self.benchmarks[key] = entry

        with open(_DATA_DIR / "cro_baseline.yaml") as f:
            baseline_data = yaml.safe_load(f)
        self.cro_baseline: dict[str, int] = baseline_data["cro_baseline_per_site_usd"]

    async def __call__(self, state: ActivationState):
        yield {
            "agent_statuses": {
                "budget": {
                    "state": "running",
                    "progress": 0,
                    "blocked_by_exception_id": None,
                    "started_at": utcnow_iso(),
                    "completed_at": None,
                }
            }
        }

        sites = state["site_selection"].ranked_sites
        therapeutic_area = state["site_selection"].therapeutic_area_detected
        procedure_profile = _ONCOLOGY_PROCEDURE_PROFILE

        async for chunk in self.llm.stream(
            prompt="...",
            mock_file="budget_response_template.json",
            mock_context={"phase": "intro", "site_count": len(sites)},
            latency_seconds=1.0,
        ):
            self.emit_thought(chunk)

        site_budgets: list[SiteBudget] = []
        total = len(sites)

        for i, site in enumerate(sites):
            budget = self._compute_site_budget(site, procedure_profile)
            site_budgets.append(budget)
            yield {
                "agent_statuses": {
                    "budget": {"progress": int((i + 1) / total * 90)}
                }
            }
            await asyncio.sleep(1.3 / total)

        total_program_cost = sum(b.total_cost_usd for b in site_budgets)
        per_site_baseline = self.cro_baseline.get(
            therapeutic_area, self.cro_baseline["default"]
        )
        cro_baseline_total = per_site_baseline * len(site_budgets)
        savings = cro_baseline_total - total_program_cost
        savings_pct = (savings / cro_baseline_total * 100) if cro_baseline_total > 0 else 0.0

        distinct_countries = len({s.country for s in sites})
        summary_parts: list[str] = []
        async for chunk in self.llm.stream(
            prompt="...",
            mock_file="budget_response_template.json",
            mock_context={
                "phase": "summary",
                "total_program_cost_m": f"{total_program_cost / 1_000_000:.1f}",
                "cro_baseline_m": f"{cro_baseline_total / 1_000_000:.1f}",
                "savings_m": f"{savings / 1_000_000:.1f}",
                "savings_pct": f"{savings_pct:.0f}",
                "site_count": len(sites),
                "country_count": distinct_countries,
            },
            latency_seconds=2.0,
        ):
            self.emit_thought(chunk)
            summary_parts.append(chunk)

        summary = "".join(summary_parts).strip()

        result = BudgetResult(
            site_budgets=site_budgets,
            total_program_cost_usd=total_program_cost,
            cro_baseline_cost_usd=float(cro_baseline_total),
            savings_vs_baseline_usd=savings,
            savings_vs_baseline_pct=savings_pct,
            summary=summary,
        )

        yield {
            "budget": result,
            "agent_statuses": {
                "budget": {
                    "state": "done",
                    "progress": 100,
                    "completed_at": utcnow_iso(),
                }
            },
        }

    def _compute_site_budget(
        self,
        site: RankedSite,
        procedure_profile: dict[str, int],
    ) -> SiteBudget:
        # Seed deterministic jitter based on site_id
        seed_int = int(hashlib.md5(site.site_id.encode()).hexdigest(), 16) % (2**32)
        rng = random.Random(seed_int)

        procedure_costs: list[ProcedureCost] = []
        for proc_id, qty in procedure_profile.items():
            benchmark = self.benchmarks.get((proc_id, site.country))
            if benchmark is None:
                # Fall back to US benchmark
                benchmark = self.benchmarks.get((proc_id, "US"))
            if benchmark is None:
                continue

            median = benchmark["median_usd"]
            jitter = rng.uniform(0.95, 1.05)
            unit_cost = median * jitter
            total_proc = unit_cost * qty
            variance_pct = (unit_cost - median) / median * 100

            procedure_costs.append(
                ProcedureCost(
                    procedure_name=benchmark["procedure_name"],
                    quantity=qty,
                    unit_cost_usd=round(unit_cost, 2),
                    total_usd=round(total_proc, 2),
                    benchmark_median_usd=float(median),
                    variance_pct=round(variance_pct, 2),
                )
            )

        total_cost = sum(p.total_usd for p in procedure_costs)
        benchmark_total = sum(p.benchmark_median_usd * p.quantity for p in procedure_costs)
        variance_from_benchmark = (
            (total_cost - benchmark_total) / benchmark_total * 100
            if benchmark_total > 0
            else 0.0
        )

        return SiteBudget(
            site_id=site.site_id,
            site_name=site.name,
            country=site.country,
            total_cost_usd=round(total_cost, 2),
            procedure_breakdown=procedure_costs,
            variance_from_benchmark_pct=round(variance_from_benchmark, 2),
        )
