from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class CTADeviation(BaseModel):
    clause_id: str
    clause_title: str
    original_text: str
    proposed_text: str
    reason: str
    severity: Literal["minor", "moderate", "major"]


class CTADiffPayload(BaseModel):
    master_cta_text: str
    proposed_redline_text: str
    deviations: list[CTADeviation]
    affected_site_ids: list[str]


ExceptionPayload = CTADiffPayload


class ExceptionResolution(BaseModel):
    action: Literal["approve", "modify", "reject"]
    payload: dict[str, Any] = {}
    resolved_at: str
    resolved_by: str = "demo_user"


class Exception(BaseModel):
    exception_id: str
    activation_id: str
    severity: Literal["info", "warn", "blocked"]
    agent_name: str
    title: str
    description: str
    site_id: str | None
    raised_at: str
    requires_human_input: bool
    resolution_options: list[Literal["approve", "modify", "reject"]]
    suggested_action: str
    payload: ExceptionPayload
    status: Literal["pending", "resolved", "rejected"]
    resolution: ExceptionResolution | None = None
