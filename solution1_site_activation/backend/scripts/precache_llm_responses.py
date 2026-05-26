"""Pre-cache LLM responses for demo reliability.

Run in fake/live mode to populate the cache file. Once populated, demo
runs in cached mode replay these responses deterministically.

Usage:
    # On personal MacBook (no Azure access):
    LLM_MODE=fake uv run python scripts/precache_llm_responses.py

    # On office laptop (with Azure access):
    LLM_MODE=live uv run python scripts/precache_llm_responses.py

Both runs produce the same cache structure. Fake mode generates deterministic
realistic responses; live mode captures real Azure outputs.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings, LLMMode
from app.utils.llm_cache import get_cache
from app.utils.llm_client import get_llm_client
from app.utils.contract_rules import get_playbook

REGULATORY_CONTEXTS = [
    {"country": "US", "protocol_indication": "oncology"},
    {"country": "DE", "protocol_indication": "oncology"},
    {"country": "FR", "protocol_indication": "oncology"},
    {"country": "UK", "protocol_indication": "oncology"},
    {"country": "BR", "protocol_indication": "oncology"},
    {"country": "JP", "protocol_indication": "oncology"},
]

IRB_CONTEXTS = [
    {"country": "US", "protocol_indication": "oncology"},
    {"country": "DE", "protocol_indication": "oncology"},
    {"country": "FR", "protocol_indication": "oncology"},
    {"country": "UK", "protocol_indication": "oncology"},
    {"country": "BR", "protocol_indication": "oncology"},
    {"country": "JP", "protocol_indication": "oncology"},
]

# Sample contexts to cache — each represents a country the demo will hit.
SAMPLE_CONTEXTS = [
    {"country": "JP", "protocol_indication": "oncology",
     "rule_ids": ["subject_injury_compensation", "ip_rights", "governing_law"]},
    {"country": "US", "protocol_indication": "oncology",
     "rule_ids": ["indemnification", "publication_rights"]},
    {"country": "DE", "protocol_indication": "oncology",
     "rule_ids": ["data_protection", "governing_law"]},
    {"country": "FR", "protocol_indication": "oncology",
     "rule_ids": ["data_protection", "language_requirement"]},
    {"country": "UK", "protocol_indication": "oncology",
     "rule_ids": ["data_protection", "research_governance"]},
    {"country": "BR", "protocol_indication": "oncology",
     "rule_ids": ["data_protection", "subject_compensation"]},
]


async def main():
    mode = settings.llm_mode
    print(f"Pre-cache run in LLM_MODE={mode.value}")
    print("=" * 60)

    if mode == LLMMode.MOCK:
        print("ERROR: Cannot pre-cache in mock mode (no LLM calls happen).")
        print("Set LLM_MODE=fake or LLM_MODE=live and rerun.")
        sys.exit(1)

    if mode == LLMMode.CACHED:
        print("ERROR: Cannot pre-cache in cached mode (would only read from cache).")
        print("Set LLM_MODE=fake or LLM_MODE=live and rerun.")
        sys.exit(1)

    cache = get_cache()
    initial_count = cache.stats()["total_entries"]
    print(f"Initial cache entries: {initial_count}")
    print()

    llm = get_llm_client()
    playbook = get_playbook()

    from app.agents.contract import ContractAgent
    agent = ContractAgent()

    print("Caching Contract Agent calls...")
    for ctx in SAMPLE_CONTEXTS:
        country = ctx["country"]
        rule_ids = ctx["rule_ids"]
        rules = [r for r in playbook.get_rules_for_country(country) if r.clause_id in rule_ids]
        if not rules:
            print(f"  SKIP {country}: no matching rules")
            continue

        protocol_context = {"protocol_indication": ctx["protocol_indication"], "protocol_phase": "III"}
        prompt = agent._build_llm_prompt(country, rules, protocol_context)

        try:
            await llm.complete(prompt=prompt, agent_name="contract", context=ctx)
            print(f"  OK  {country} ({len(rule_ids)} rules)")
        except Exception as e:
            print(f"  ERR {country}: {type(e).__name__}: {e}")

    # Cache Regulatory Agent calls
    print("\nCaching Regulatory Agent calls...")
    from app.agents.regulatory import RegulatoryAgent
    from app.utils.regulatory_rules import get_regulatory_playbook

    reg_playbook = get_regulatory_playbook()
    reg_agent = RegulatoryAgent()

    for ctx in REGULATORY_CONTEXTS:
        country = ctx["country"]
        rule = reg_playbook.get_rule(country)
        if rule is None:
            print(f"  SKIP {country}: no rule")
            continue

        protocol_context = {
            "protocol_indication": ctx["protocol_indication"],
            "protocol_phase": "III",
        }
        prompt = reg_agent._build_llm_prompt(country, rule, protocol_context)

        try:
            await llm.complete(prompt=prompt, agent_name="regulatory", context=ctx)
            print(f"  OK  {country} ({rule.authority})")
        except Exception as e:
            print(f"  ERR {country}: {type(e).__name__}: {e}")

    # Cache IRB Agent calls
    print("\nCaching IRB Agent calls...")
    from app.agents.irb import IRBAgent
    from app.utils.irb_rules import get_irb_playbook

    irb_playbook = get_irb_playbook()
    irb_agent = IRBAgent()

    for ctx in IRB_CONTEXTS:
        country = ctx["country"]
        rule = irb_playbook.get_rule(country)
        if rule is None:
            print(f"  SKIP {country}: no rule")
            continue

        protocol_context = {
            "protocol_indication": ctx["protocol_indication"],
            "protocol_phase": "III",
        }
        prompt = irb_agent._build_llm_prompt(country, rule, protocol_context)

        try:
            await llm.complete(prompt=prompt, agent_name="irb", context=ctx)
            print(f"  OK  {country} (langs: {','.join(rule.languages_required)})")
        except Exception as e:
            print(f"  ERR {country}: {type(e).__name__}: {e}")

    final_count = cache.stats()["total_entries"]
    print()
    print(f"Cache entries: {initial_count} -> {final_count} (+{final_count - initial_count} new)")
    print(f"Cache file: {cache.stats()['cache_file']}")


if __name__ == "__main__":
    asyncio.run(main())
