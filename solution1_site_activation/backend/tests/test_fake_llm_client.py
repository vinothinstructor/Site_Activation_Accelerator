"""Tests for FakeLLMClient — verify deterministic realistic responses."""

import json
import pytest
from app.utils.llm_client import FakeLLMClient
from app.utils.llm_responses import parse_llm_contract_response


@pytest.mark.asyncio
async def test_fake_contract_japan_returns_three_deviations():
    client = FakeLLMClient()
    context = {
        "country": "JP",
        "protocol_indication": "oncology",
        "rule_ids": ["subject_injury_compensation", "ip_rights", "governing_law"],
    }
    response = await client.complete(prompt="any prompt", agent_name="contract", context=context)

    parsed = parse_llm_contract_response(response)
    assert parsed is not None
    assert parsed.country == "JP"
    assert len(parsed.deviations) == 3
    severities = [d.severity for d in parsed.deviations]
    assert "MAJOR" in severities


@pytest.mark.asyncio
async def test_fake_contract_us_returns_auto_approve_deviations():
    client = FakeLLMClient()
    context = {
        "country": "US",
        "protocol_indication": "oncology",
        "rule_ids": ["indemnification", "publication_rights"],
    }
    response = await client.complete(prompt="any prompt", agent_name="contract", context=context)

    parsed = parse_llm_contract_response(response)
    assert parsed is not None
    assert parsed.country == "US"
    assert len(parsed.deviations) == 2


@pytest.mark.asyncio
async def test_fake_contract_deterministic_same_context_same_response():
    client = FakeLLMClient()
    context = {"country": "DE", "protocol_indication": "oncology"}

    r1 = await client.complete(prompt="prompt", agent_name="contract", context=context)
    r2 = await client.complete(prompt="prompt", agent_name="contract", context=context)
    assert r1 == r2


@pytest.mark.asyncio
async def test_fake_falls_back_for_unknown_agent():
    client = FakeLLMClient()
    response = await client.complete(prompt="x", agent_name="future_agent", context={})
    assert response == "__MOCK_FALLBACK__"


@pytest.mark.asyncio
async def test_fake_writes_to_cache():
    from app.utils.llm_cache import get_cache

    cache = get_cache()
    client = FakeLLMClient()

    prompt = "unique_test_prompt_xyz_123"
    context = {"country": "FR", "protocol_indication": "endocrinology"}

    await client.complete(
        prompt=prompt,
        agent_name="contract",
        context=context,
    )

    key = cache.make_key("contract", prompt, context)
    assert cache.has(key), f"Cache should contain key {key} after FakeLLMClient.complete()"

    entry = cache.get(key)
    assert entry is not None
    assert entry.get("response"), "Cached response should not be empty"


@pytest.mark.asyncio
async def test_fake_response_is_valid_json():
    client = FakeLLMClient()
    context = {"country": "UK", "protocol_indication": "oncology"}
    response = await client.complete(prompt="test", agent_name="contract", context=context)
    data = json.loads(response)
    assert "country" in data
    assert "deviations" in data
    assert isinstance(data["deviations"], list)


@pytest.mark.asyncio
async def test_fake_all_deviations_have_required_fields():
    client = FakeLLMClient()
    for country in ["JP", "US", "DE", "FR", "UK", "BR"]:
        context = {"country": country, "protocol_indication": "oncology"}
        response = await client.complete(prompt="test", agent_name="contract", context=context)
        parsed = parse_llm_contract_response(response)
        assert parsed is not None, f"Failed to parse response for {country}"
        for dev in parsed.deviations:
            assert dev.clause_id, f"{country}: missing clause_id"
            assert dev.original_text, f"{country}: missing original_text"
            assert dev.proposed_text, f"{country}: missing proposed_text"
            assert dev.severity in ("MAJOR", "MODERATE", "MINOR"), f"{country}: invalid severity {dev.severity}"
