"""Tests for audit trail document generation."""

import pytest
from app.documents.audit_trail import generate_audit_trail
from app.state.exceptions import Exception as ExceptionRecord, ExceptionResolution, CTADiffPayload, CTADeviation
from app.tests.helpers import make_test_state
from app.utils.time import utcnow_iso


def _make_deviation():
    return CTADeviation(
        clause_id="clause_001",
        clause_title="Indemnification",
        original_text="Sponsor indemnifies site.",
        proposed_text="Site indemnifies sponsor.",
        reason="Local regulation requires site liability.",
        severity="major",
    )


def _make_exception(with_resolution=False, with_modifications=False):
    payload = CTADiffPayload(
        master_cta_text="Master CTA text.",
        proposed_redline_text="Redlined text.",
        deviations=[_make_deviation()],
        affected_site_ids=["SITE_001"],
    )
    resolution = None
    if with_resolution:
        mod_payload = {}
        if with_modifications:
            mod_payload = {"deviation_edits": {"clause_001": "Mutually agreed indemnification."}}
        resolution = ExceptionResolution(
            action="modify" if with_modifications else "approve",
            payload=mod_payload,
            resolved_at=utcnow_iso(),
            resolved_by="demo_user",
        )
    return ExceptionRecord(
        exception_id="exc_001",
        activation_id="test-activation-id",
        severity="blocked",
        agent_name="contract",
        title="Major CTA deviation requiring review",
        description="Site proposed major changes to indemnification clause.",
        site_id="SITE_001",
        raised_at=utcnow_iso(),
        requires_human_input=True,
        resolution_options=["approve", "modify", "reject"],
        suggested_action="Review and approve or modify the proposed redline.",
        payload=payload,
        status="resolved" if with_resolution else "pending",
        resolution=resolution,
    )


def test_audit_trail_no_exceptions():
    """Should work cleanly when no exceptions occurred."""
    state = make_test_state()
    filename, content = generate_audit_trail(state)
    assert filename == "06_audit_trail.html"
    assert "Audit Trail" in content
    assert "test-activation-id" in content
    assert "No exceptions logged" in content


def test_audit_trail_with_pending_exception():
    """Should render an exception with no resolution without crashing."""
    state = make_test_state()
    state["exceptions"] = [_make_exception(with_resolution=False)]
    filename, content = generate_audit_trail(state)
    assert filename == "06_audit_trail.html"
    assert "Major CTA deviation" in content
    assert "BLOCKED" in content


def test_audit_trail_with_resolved_exception():
    """Should not crash when exception.resolution is a structured Pydantic model."""
    state = make_test_state()
    state["exceptions"] = [_make_exception(with_resolution=True)]
    filename, content = generate_audit_trail(state)
    assert filename == "06_audit_trail.html"
    assert "approve" in content


def test_audit_trail_with_modifications():
    """Should correctly count and display operator modifications."""
    state = make_test_state()
    state["exceptions"] = [_make_exception(with_resolution=True, with_modifications=True)]
    filename, content = generate_audit_trail(state)
    assert filename == "06_audit_trail.html"
    assert "Operator modifications applied" in content
    assert "clause_001" in content


def test_audit_trail_fallback_on_error():
    """If something goes wrong, should produce fallback HTML not crash."""
    class BrokenState:
        activation_id = "test_id"

        def __getattr__(self, name):
            raise AttributeError(f"intentional test error: {name}")

        def get(self, key, default=None):
            if key == "activation_id":
                return "test_id"
            raise AttributeError(f"intentional test error: {key}")

    filename, content = generate_audit_trail(BrokenState())
    assert filename == "06_audit_trail.html"
    assert "test_id" in content
    assert "failed" in content.lower()
