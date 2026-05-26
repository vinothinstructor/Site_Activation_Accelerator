"""Tests for IRB Agent's LLM integration."""

import pytest
from app.utils.irb_rules import get_irb_playbook
from app.utils.llm_responses import parse_llm_irb_response


def test_irb_rules_load():
    pb = get_irb_playbook()
    countries = pb.get_all_countries()
    assert "US" in countries
    assert "JP" in countries


def test_irb_japan_requires_japanese():
    pb = get_irb_playbook()
    rule = pb.get_rule("JP")
    assert "ja" in rule.languages_required
    assert "en" in rule.languages_required


def test_irb_japan_is_pending():
    pb = get_irb_playbook()
    rule = pb.get_rule("JP")
    assert rule.submission_status == "pending"
    assert rule.typical_approval_days == 21


def test_irb_us_only_english():
    pb = get_irb_playbook()
    rule = pb.get_rule("US")
    assert rule.languages_required == ["en"]
    assert rule.submission_status == "ready"


def test_irb_all_six_countries_loaded():
    pb = get_irb_playbook()
    for country in ("US", "DE", "FR", "UK", "BR", "JP"):
        assert pb.get_rule(country) is not None, f"Missing rule for {country}"


def test_parse_llm_irb_response_valid():
    raw = """
    {
      "country": "JP",
      "languages_required": ["en", "ja"],
      "typical_approval_days": 21,
      "status": "pending",
      "ethics_body": "Site IRB",
      "icf_drafts": [
        {"language": "en", "status": "ready", "sections": {"study_title": "Test"}},
        {"language": "ja", "status": "draft", "sections": {"study_title": "[JA TRANSLATION] Test"}}
      ],
      "cultural_notes": "Family involvement expected"
    }
    """
    parsed = parse_llm_irb_response(raw)
    assert parsed is not None
    assert parsed.country == "JP"
    assert len(parsed.icf_drafts) == 2
    assert parsed.icf_drafts[0].language == "en"
    assert parsed.icf_drafts[1].language == "ja"


def test_parse_llm_irb_response_malformed_returns_none():
    assert parse_llm_irb_response("not json") is None
    assert parse_llm_irb_response("") is None
    assert parse_llm_irb_response("__MOCK_FALLBACK__") is None


@pytest.mark.asyncio
async def test_fake_irb_japan_returns_japanese_draft():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    raw = await client.complete(
        prompt="test",
        agent_name="irb",
        context={"country": "JP", "protocol_indication": "oncology"},
    )
    parsed = parse_llm_irb_response(raw)
    assert parsed is not None
    assert "ja" in parsed.languages_required
    assert any(d.language == "ja" for d in parsed.icf_drafts)
    assert "Article 20" in parsed.cultural_notes or "Japanese" in parsed.cultural_notes


@pytest.mark.asyncio
async def test_fake_irb_us_only_english_draft():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    raw = await client.complete(
        prompt="test",
        agent_name="irb",
        context={"country": "US", "protocol_indication": "oncology"},
    )
    parsed = parse_llm_irb_response(raw)
    assert parsed is not None
    assert parsed.languages_required == ["en"]
    assert len(parsed.icf_drafts) == 1
    assert parsed.icf_drafts[0].language == "en"


@pytest.mark.asyncio
async def test_fake_irb_brazil_has_portuguese():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    raw = await client.complete(
        prompt="test",
        agent_name="irb",
        context={"country": "BR", "protocol_indication": "oncology"},
    )
    parsed = parse_llm_irb_response(raw)
    assert parsed is not None
    assert "pt" in parsed.languages_required
    assert any(d.language == "pt" for d in parsed.icf_drafts)
    assert "CONEP" in parsed.cultural_notes or "Brazilian" in parsed.cultural_notes


@pytest.mark.asyncio
async def test_fake_irb_all_countries_return_valid_response():
    from app.utils.llm_client import FakeLLMClient

    client = FakeLLMClient()
    for country in ("US", "DE", "FR", "UK", "BR", "JP"):
        raw = await client.complete(
            prompt="test",
            agent_name="irb",
            context={"country": country, "protocol_indication": "oncology"},
        )
        parsed = parse_llm_irb_response(raw)
        assert parsed is not None, f"Failed to parse response for {country}"
        assert parsed.country == country
        assert parsed.status in ("ready", "draft", "pending")
        assert len(parsed.icf_drafts) > 0, f"{country}: no ICF drafts"
        for draft in parsed.icf_drafts:
            assert draft.language, f"{country}: draft missing language"
            assert draft.sections, f"{country}/{draft.language}: no sections"
