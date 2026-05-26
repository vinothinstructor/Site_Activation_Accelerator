"""Tests for Contract Agent LLM integration paths."""

import pytest
from unittest.mock import patch, AsyncMock
from app.config import settings, LLMMode
from app.agents.contract import ContractAgent
from app.utils.contract_rules import get_playbook
from app.state.exceptions import CTADeviation
from app.tests.helpers import make_test_state


def test_contract_rules_japan_has_three_escalation_rules():
    playbook = get_playbook()
    rules = playbook.get_escalation_rules("JP")
    assert len(rules) == 3
    clause_ids = {r.clause_id for r in rules}
    assert clause_ids == {"subject_injury_compensation", "ip_rights", "governing_law"}


def test_contract_rules_us_has_no_escalation():
    playbook = get_playbook()
    assert playbook.get_escalation_rules("US") == []


def test_contract_rules_us_has_two_auto_approve():
    playbook = get_playbook()
    rules = playbook.get_auto_approve_rules("US")
    assert len(rules) == 2


def test_mock_mode_does_not_use_llm(monkeypatch):
    """In mock mode, _use_llm() returns False — LLM client never called."""
    monkeypatch.setattr(settings, "llm_mode", LLMMode.MOCK)
    agent = ContractAgent()
    assert not agent._use_llm()


def test_fake_mode_uses_llm(monkeypatch):
    """In fake mode, _use_llm() returns True."""
    monkeypatch.setattr(settings, "llm_mode", LLMMode.FAKE)
    agent = ContractAgent()
    assert agent._use_llm()


@pytest.mark.asyncio
async def test_get_deviations_for_rules_fake_mode(monkeypatch):
    """In fake mode, _get_deviations_for_rules returns CTADeviation objects."""
    monkeypatch.setattr(settings, "llm_mode", LLMMode.FAKE)
    agent = ContractAgent()
    playbook = get_playbook()
    rules = playbook.get_escalation_rules("JP")

    from app.utils.llm_client import FakeLLMClient
    llm = FakeLLMClient()

    deviations = await agent._get_deviations_for_rules(
        rules, "JP", llm, {"protocol_indication": "oncology", "protocol_phase": "III"}
    )

    assert len(deviations) == 3
    assert all(isinstance(d, CTADeviation) for d in deviations)
    assert all(d.clause_id for d in deviations)
    assert all(d.proposed_text for d in deviations)
    assert all(d.reason for d in deviations)


@pytest.mark.asyncio
async def test_get_deviations_falls_back_on_malformed_response(monkeypatch):
    """If LLM returns garbage, falls back to templates without crashing."""
    monkeypatch.setattr(settings, "llm_mode", LLMMode.FAKE)
    agent = ContractAgent()
    playbook = get_playbook()
    rules = playbook.get_auto_approve_rules("DE")

    class GarbageLLM:
        async def complete(self, **kwargs):
            return "this is not json at all!!!"

    deviations = await agent._get_deviations_for_rules(
        rules, "DE", GarbageLLM(), {"protocol_indication": "oncology"}
    )
    # Falls back to template deviations — should not crash
    assert isinstance(deviations, list)


@pytest.mark.asyncio
async def test_get_deviations_falls_back_on_llm_exception(monkeypatch):
    """If LLM raises an exception, falls back to templates without crashing."""
    monkeypatch.setattr(settings, "llm_mode", LLMMode.FAKE)
    agent = ContractAgent()
    playbook = get_playbook()
    rules = playbook.get_auto_approve_rules("US")

    class ErrorLLM:
        async def complete(self, **kwargs):
            raise RuntimeError("Network timeout")

    deviations = await agent._get_deviations_for_rules(
        rules, "US", ErrorLLM(), {"protocol_indication": "oncology"}
    )
    assert isinstance(deviations, list)


def test_build_llm_prompt_contains_country_and_rules():
    agent = ContractAgent()
    playbook = get_playbook()
    rules = playbook.get_escalation_rules("JP")
    prompt = agent._build_llm_prompt("JP", rules, {"protocol_indication": "oncology", "protocol_phase": "III"})

    assert "JP" in prompt
    assert "subject_injury_compensation" in prompt or "Subject Injury" in prompt
    assert "oncology" in prompt
    assert '"country"' in prompt  # JSON format instruction
