from typing import Literal

from pydantic import BaseModel, Field


class Site(BaseModel):
    site_id: str
    name: str
    country: str
    city: str
    principal_investigator: str
    therapeutic_areas: list[str]
    past_trial_count: int
    avg_enrollment_performance: float
    avg_screen_failure_rate: float
    regulatory_complexity_score: float
    avacare_network_member: bool


class RankedSite(BaseModel):
    site_id: str
    name: str
    country: str
    city: str
    principal_investigator: str
    therapeutic_areas: list[str]
    past_trial_count: int
    avg_enrollment_performance: float
    avg_screen_failure_rate: float
    regulatory_complexity_score: float
    avacare_network_member: bool
    rank: int
    score: int
    reasoning: str


class SiteSelectionResult(BaseModel):
    ranked_sites: list[RankedSite]
    total_candidates_evaluated: int
    evaluation_time_ms: int
    country_distribution: dict[str, int]
    therapeutic_area_detected: str


class ActivationRequest(BaseModel):
    protocol_synopsis: str
    target_countries: list[str] = ["US", "DE", "FR", "JP", "UK", "BR"]


class HealthResponse(BaseModel):
    status: str
    llm_mode: str


# ── Feasibility Agent ──────────────────────────────────────────────────────────

class FeasibilityRiskFlag(BaseModel):
    site_id: str
    risk_type: Literal["enrollment", "competition", "indication_yield"]
    severity: Literal["low", "medium", "high"]
    note: str


class FeasibilityResult(BaseModel):
    summary: str
    risk_flags: list[FeasibilityRiskFlag]
    overall_feasibility: Literal["high", "moderate", "low"]


# ── Contract Agent ─────────────────────────────────────────────────────────────

from app.state.exceptions import CTADeviation  # noqa: E402


class CTARedline(BaseModel):
    site_id: str
    site_name: str
    country: str
    redline_summary: str
    deviations: list[CTADeviation]
    status: Literal[
        "approved",                   # AI-proposed redlines applied as-is
        "modified",                   # user edited at least one deviation
        "rejected_manual_handling",   # rejected by operator; manual legal handling required
        "ai_default",                 # non-exception site; went through standard flow
    ]
    operator_modifications: dict[str, str] = {}   # clause_id → operator-edited text


class ContractResult(BaseModel):
    redlines: list[CTARedline]
    total_sites_processed: int
    sites_with_exceptions: list[str]
    # Breakdown counters
    sites_approved_count: int          # status in ("approved", "ai_default")
    sites_modified_count: int          # status == "modified"
    sites_rejected_count: int          # status == "rejected_manual_handling"
    # Precomputed for dashboard display
    outcome_summary: str               # e.g. "11 redlined · 3 with operator modifications"


# ── Budget Agent ───────────────────────────────────────────────────────────────

class ProcedureCost(BaseModel):
    procedure_name: str
    quantity: int
    unit_cost_usd: float
    total_usd: float
    benchmark_median_usd: float
    variance_pct: float


class SiteBudget(BaseModel):
    site_id: str
    site_name: str
    country: str
    total_cost_usd: float
    procedure_breakdown: list[ProcedureCost]
    variance_from_benchmark_pct: float


class BudgetResult(BaseModel):
    site_budgets: list[SiteBudget]
    total_program_cost_usd: float
    cro_baseline_cost_usd: float
    savings_vs_baseline_usd: float
    savings_vs_baseline_pct: float
    summary: str


# ── Regulatory Agent ───────────────────────────────────────────────────────────

class RegulatoryChecklistItem(BaseModel):
    item: str
    status: Literal["complete", "in_progress", "blocked"]
    note: str
    estimated_completion_days: int


class RegulatoryCountryStatus(BaseModel):
    country: str
    country_name: str
    overall_status: Literal["green", "amber", "red"]
    checklist: list[RegulatoryChecklistItem]
    submission_notes: str = ""
    risks_identified: list[str] = Field(default_factory=list)


class RegulatoryResult(BaseModel):
    country_statuses: list[RegulatoryCountryStatus]
    total_countries: int
    countries_on_track: int


# ── IRB Agent ──────────────────────────────────────────────────────────────────

class CountryICFStatus(BaseModel):
    country: str
    icf_status: Literal["ready", "draft", "pending"]
    localizations: list[str]
    estimated_ready_days: int
    notes: str


class IRBResult(BaseModel):
    country_icf_statuses: list[CountryICFStatus]
    countries_ready: int
    countries_pending: int
    summary: str
