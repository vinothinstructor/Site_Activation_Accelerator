"""Tests for Regulatory Agent's LLM integration."""

import pytest
from app.utils.regulatory_rules import get_regulatory_playbook
from app.utils.llm_responses import parse_llm_regulatory_response


def test_regulatory_rules_load():
    pb = get_regulatory_playbook()
    countries = pb.get_all_countries()
    assert "US" in countries
    assert "JP" in countries


def test_regulatory_japan_is_high_complexity():
    pb = get_regulatory_playbook()
    rule = pb.get_rule("JP")
    assert rule.complexity == "high"
    assert rule.authority == "PMDA"


def test_regulatory_us_is_low_complexity():
    pb = get_regulatory_playbook()
    rule = pb.get_rule("US")
    assert rule.complexity == "low"
    assert rule.timeline_days == 30


def test_regulatory_all_six_countries_loaded():
    pb = get_regulatory_playbook()
    for country in ("US", "DE", "FR", "UK", "BR", "JP"):
        assert pb.get_rule(country) is not None, f"Missing rule for {country}"


def test_parse_llm_regulatory_response_valid():
    raw = (
        '{"country": "US", "authority": "FDA", "submission_type": "IND",'
        ' "status": "green", "timeline_days": 30,'
        ' "checklist": [{"item": "Form 1571", "status": "ready", "notes": ""}],'
        ' "submission_notes": "", "risks_identified": []}'
    )
    parsed = parse_llm_regulatory_response(raw)
    assert parsed is not None
    assert parsed.country == "US"
    assert parsed.status == "green"
    assert len(parsed.checklist) == 1


def test_parse_llm_regulatory_response_malformed_returns_none():
    assert parse_llm_regulatory_response("not json") is None
    assert parse_llm_regulatory_response("") is None
    assert parse_llm_regulatory_response("__MOCK_FALLBACK__") is None


def test_parse_llm_regulatory_response_strips_markdown_fences():
    raw = '```json\n{"country":"US","authority":"FDA","submission_type":"IND","status":"green","timeline_days":30,"checklist":[],"submission_notes":"","risks_identified":[]}\n```'
    parsed = parse_llm_regulatory_response(raw)
    assert parsed is not None
    assert parsed.country == "US"


@pytest.mark.asyncio
async def test_fake_regulatory_japan_returns_amber():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    raw = await client.complete(
        prompt="test",
        agent_name="regulatory",
        context={"country": "JP", "protocol_indication": "oncology"},
    )
    parsed = parse_llm_regulatory_response(raw)
    assert parsed is not None
    assert parsed.status == "amber"
    assert len(parsed.risks_identified) > 0
    assert parsed.authority == "PMDA"


@pytest.mark.asyncio
async def test_fake_regulatory_us_returns_green():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    raw = await client.complete(
        prompt="test",
        agent_name="regulatory",
        context={"country": "US", "protocol_indication": "oncology"},
    )
    parsed = parse_llm_regulatory_response(raw)
    assert parsed is not None
    assert parsed.status == "green"
    assert parsed.authority == "FDA"


@pytest.mark.asyncio
async def test_fake_regulatory_br_returns_amber_with_risks():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    raw = await client.complete(
        prompt="test",
        agent_name="regulatory",
        context={"country": "BR", "protocol_indication": "oncology"},
    )
    parsed = parse_llm_regulatory_response(raw)
    assert parsed is not None
    assert parsed.status == "amber"
    assert parsed.authority == "ANVISA"
    assert len(parsed.risks_identified) > 0


@pytest.mark.asyncio
async def test_fake_regulatory_all_countries_return_valid_response():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    for country in ("US", "DE", "FR", "UK", "BR", "JP"):
        raw = await client.complete(
            prompt="test",
            agent_name="regulatory",
            context={"country": country, "protocol_indication": "oncology"},
        )
        parsed = parse_llm_regulatory_response(raw)
        assert parsed is not None, f"Failed to parse response for {country}"
        assert parsed.country == country
        assert parsed.status in ("green", "amber", "red")
        assert len(parsed.checklist) > 0, f"{country}: empty checklist"
