"""
LLM client abstraction layer.

Controls whether the application uses real Azure OpenAI or pre-recorded mock
responses via the LLM_MODE environment variable:
  LLM_MODE=mock   (default) — returns canned responses from backend/app/mocks/
  LLM_MODE=azure  — makes real Azure OpenAI API calls

Application code always calls get_llm_client() and never instantiates either
client directly.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import AsyncIterator, Any


class LLMClient(ABC):
    """Abstract interface for all LLM backends."""

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 2.0,
        **kwargs,
    ) -> str: ...

    @abstractmethod
    async def stream(self, prompt: str, **kwargs) -> AsyncIterator[str]: ...


class MockLLMClient(LLMClient):
    """
    Returns pre-recorded or template-rendered responses from the mocks directory.

    Supports two mock file formats:
    - Static JSON (Phase 1 style): returns the raw file content.
    - Templated JSON: has a "templates" key; picks a template based on
      selection_rules matched against mock_context, then fills {placeholder}
      references using dotted-path lookups into the context dict.

    Simulates LLM latency via asyncio.sleep so UI loading states are visible.
    Streaming is simulated by yielding the response in word-level chunks.
    """

    def __init__(self, mocks_dir: Path) -> None:
        self.mocks_dir = mocks_dir

    async def complete(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 2.0,
        **kwargs,
    ) -> str:
        await asyncio.sleep(latency_seconds)

        if mock_file is None:
            return "Mock response (no mock_file specified)"

        with open(self.mocks_dir / mock_file) as f:
            template_data = json.load(f)

        # Templated mock: pick and fill a reasoning template
        if isinstance(template_data, dict) and "templates" in template_data:
            return self._render_templated_mock(template_data, mock_context or {})

        # Static mock (Phase 1 style): return serialized content
        if isinstance(template_data, (dict, list)):
            return json.dumps(template_data)
        return str(template_data)

    def _render_templated_mock(self, template_data: dict, context: dict) -> str:
        """
        Picks a template by evaluating selection_rules against context,
        then fills {dotted.path} placeholders from the context dict.

        Template file structure:
        {
          "templates": { "key": "text with {site.name} placeholders" },
          "selection_rules": [
            {"if": {"therapeutic_area": "oncology", "rank": [1, 2, 3]}, "use": "template_key"}
          ],
          "default": "generic"
        }
        """
        rules = template_data.get("selection_rules", [])
        templates = template_data.get("templates", {})
        default_key = template_data.get("default", "generic")

        chosen_template = templates.get(default_key, "")
        for rule in rules:
            condition = rule.get("if", {})
            if self._matches_condition(condition, context):
                chosen_template = templates.get(rule["use"], chosen_template)
                break

        def replace_placeholder(match: re.Match) -> str:
            path = match.group(1)
            value = self._get_nested(context, path)
            return str(value) if value is not None else f"{{{path}}}"

        return re.sub(r"\{([a-zA-Z0-9_.]+)\}", replace_placeholder, chosen_template)

    def _matches_condition(self, condition: dict, context: dict) -> bool:
        for key, expected in condition.items():
            actual = self._get_nested(context, key)
            if isinstance(expected, list):
                if actual not in expected:
                    return False
            elif isinstance(expected, bool):
                if actual != expected:
                    return False
            else:
                if actual != expected:
                    return False
        return True

    def _get_nested(self, obj: Any, path: str) -> Any:
        """Traverse a dotted path through nested dicts."""
        parts = path.split(".")
        value = obj
        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = getattr(value, part, None)
            if value is None:
                return None
        return value

    async def stream(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 3.0,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Yield the mock response in ~5-word chunks spread across latency_seconds.

        When the mock file contains a template structure, renders it with mock_context
        first (same logic as complete()), then streams the rendered text word-by-word.
        """
        if mock_file is None:
            yield "Mock streaming response"
            return

        with open(self.mocks_dir / mock_file) as f:
            template_data = json.load(f)

        if isinstance(template_data, dict) and "templates" in template_data:
            content = self._render_templated_mock(template_data, mock_context or {})
        elif isinstance(template_data, (dict, list)):
            content = json.dumps(template_data)
        else:
            content = str(template_data)

        words = content.split()
        chunk_size = 5
        total_chunks = max(1, len(words) // chunk_size)
        delay_per_chunk = latency_seconds / total_chunks

        for i in range(0, len(words), chunk_size):
            await asyncio.sleep(delay_per_chunk)
            chunk = " ".join(words[i : i + chunk_size]) + " "
            yield chunk


class AzureOpenAIClient(LLMClient):
    """
    Real Azure OpenAI backend using the openai SDK's AsyncAzureOpenAI client.

    Requires environment variables:
      AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT
    The mock_context parameter is accepted but ignored — the prompt already
    contains all site data.
    """

    def __init__(self, api_key: str, endpoint: str, deployment: str) -> None:
        from openai import AsyncAzureOpenAI

        self._client = AsyncAzureOpenAI(
            api_key=api_key,
            azure_endpoint=endpoint,
            api_version="2024-08-01-preview",
        )
        self._deployment = deployment

    async def complete(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        response = await self._client.chat.completions.create(
            model=self._deployment,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    async def stream(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        response = await self._client.chat.completions.create(
            model=self._deployment,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in response:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta


class FakeLLMClient(LLMClient):
    """Returns realistic deterministic JSON simulating real LLM responses.

    Used for testing the full LLM pipeline without Azure access. Writes responses
    to the cache exactly like LiveLLMClient, so a fake-mode pre-cache run builds
    a real cache file usable with cached mode.
    """

    def __init__(self) -> None:
        from app.utils.llm_cache import get_cache
        self.cache = get_cache()
        self._mock = MockLLMClient(mocks_dir=Path(__file__).parent.parent / "mocks")

    async def stream(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 3.0,
        **kwargs,
    ) -> AsyncIterator[str]:
        async for chunk in self._mock.stream(
            prompt, mock_file=mock_file, mock_context=mock_context,
            latency_seconds=latency_seconds, **kwargs
        ):
            yield chunk

    async def complete(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 0.0,
        agent_name: str = "unknown",
        context: dict | None = None,
        **kwargs,
    ) -> str:
        effective_context = context if context is not None else mock_context

        if agent_name == "contract":
            response_data = self._fake_contract_response(effective_context or {})
        elif agent_name == "regulatory":
            response_data = self._fake_regulatory_response(effective_context or {})
        elif agent_name == "irb":
            response_data = self._fake_irb_response(effective_context or {})
        else:
            return "__MOCK_FALLBACK__"

        result = json.dumps(response_data, indent=2)

        key = self.cache.make_key(agent_name, prompt, effective_context)
        self.cache.set(key, result, metadata={
            "agent": agent_name,
            "source": "fake",
            "context_country": (effective_context or {}).get("country"),
        })

        return result

    def _fake_contract_response(self, context: dict) -> dict:
        """Construct a realistic fake response for the Contract Agent."""
        from app.utils.contract_rules import get_playbook

        country = context.get("country", "US")
        protocol_indication = context.get("protocol_indication", "oncology")
        playbook = get_playbook()
        rules = playbook.get_rules_for_country(country)

        deviations = [
            {
                "clause_id": rule.clause_id,
                "clause_title": rule.clause_title,
                "original_text": self._sample_master_text(rule.clause_id),
                "proposed_text": self._fake_redline_for_rule(rule, country, protocol_indication),
                "reasoning": f"Per {rule.legal_basis}: {rule.guidance[:200]}",
                "severity": rule.severity,
                "confidence": 0.92,
            }
            for rule in rules
        ]

        return {
            "country": country,
            "deviations": deviations,
            "overall_summary": (
                f"Analysis complete for {country}. {len(deviations)} clause-level redlines "
                f"proposed based on local regulatory requirements for {protocol_indication} trials."
            ),
        }

    def _sample_master_text(self, clause_id: str) -> str:
        samples = {
            "subject_injury_compensation": (
                "Sponsor shall provide compensation for trial-related injuries pursuant to "
                "applicable law and standard industry practice. Compensation shall be based "
                "on demonstrated negligence by sponsor or its agents."
            ),
            "ip_rights": (
                "All intellectual property arising from trial activities shall vest solely "
                "in Sponsor. Site and Investigators waive all claims to inventions made "
                "in the course of trial performance."
            ),
            "governing_law": (
                "This Agreement shall be governed by and construed in accordance with the "
                "laws of the State of Delaware, USA. Any disputes shall be resolved in "
                "the courts of Delaware."
            ),
            "data_protection": (
                "Sponsor and Site shall comply with all applicable data protection laws "
                "in their respective jurisdictions for handling Personal Data collected "
                "during the trial."
            ),
            "indemnification": (
                "Each party shall indemnify the other against claims arising from its own "
                "negligence or breach of this Agreement."
            ),
            "publication_rights": (
                "Sponsor shall have the right to review and comment on all publications "
                "arising from the trial for a period of sixty (60) days prior to submission."
            ),
            "language_requirement": (
                "This Agreement is executed in English."
            ),
            "research_governance": (
                "Site shall conduct the trial in accordance with applicable research "
                "governance frameworks and ethical guidelines."
            ),
            "subject_compensation": (
                "Subject compensation shall be commensurate with the time and effort "
                "required for trial participation."
            ),
        }
        return samples.get(clause_id, "Standard master CTA clause text applies.")

    def _fake_redline_for_rule(self, rule, country: str, indication: str) -> str:
        """Generate plausible-looking redline text for a country/clause combination."""
        templates: dict[str, dict[str, str]] = {
            "subject_injury_compensation": {
                "JP": (
                    f"Sponsor shall provide no-fault compensation for trial-related injuries "
                    f"pursuant to Japanese Clinical Trial Act Article 20 and Pharmaceutical Affairs Law. "
                    f"Sponsor shall maintain compensation insurance per Ministry of Health, Labour and Welfare "
                    f"requirements covering all participants enrolled at the Site. Compensation shall be "
                    f"provided regardless of demonstration of negligence, in accordance with JCPA standardized "
                    f"injury compensation guidelines. Amounts shall align with Japanese tort law precedent for "
                    f"comparable {indication} trial injuries."
                ),
            },
            "ip_rights": {
                "JP": (
                    f"Intellectual property arising from trial activities shall be governed by Japanese "
                    f"Technology Transfer Act (TLO Act) and Patent Act Article 35. Inventions made by "
                    f"Investigators using Site facilities shall be subject to institutional review and "
                    f"potential Site IP claims under applicable Japanese university IP frameworks. Sponsor "
                    f"and Site shall negotiate in good faith regarding employee invention assignments and "
                    f"any reasonable consideration owed to inventors under Article 35."
                ),
            },
            "governing_law": {
                "JP": (
                    f"This Agreement, for all activities conducted at the Japan-based Site, shall be "
                    f"governed by and construed in accordance with the laws of Japan. Any disputes shall "
                    f"be resolved in Tokyo District Court or, at the parties' mutual election, by "
                    f"arbitration administered by the Japan Commercial Arbitration Association (JCAA). "
                    f"Where this Agreement exists in both English and Japanese versions, the Japanese "
                    f"version shall be authoritative."
                ),
                "DE": (
                    f"This Agreement, for activities conducted at the German-based Site, shall be governed "
                    f"by German law. Disputes shall be resolved in the competent courts of the German "
                    f"federal state in which the Site is located."
                ),
            },
            "data_protection": {
                "DE": (
                    f"Sponsor and Site shall comply with EU GDPR Regulation 2016/679 and the German "
                    f"Federal Data Protection Act (BDSG). Processing of Personal Data shall be conducted "
                    f"on the lawful basis of Article 6(1)(f) for performance of the clinical trial and "
                    f"Article 9(2)(i) for processing of health data necessary for public health purposes. "
                    f"Sponsor's Data Protection Officer contact details shall be provided to the Site upon "
                    f"contract execution. Data subject requests shall be handled in accordance with "
                    f"Articles 12-22 of GDPR."
                ),
                "FR": (
                    f"Sponsor and Site shall comply with EU GDPR Regulation 2016/679 and the French "
                    f"Loi Informatique et Libertés (Law of 6 January 1978, as amended). Processing shall "
                    f"adhere to CNIL guidelines for clinical research data. Sponsor's Data Protection "
                    f"Officer contact and procedures for handling data subject requests shall be set forth "
                    f"in the Data Processing Agreement annexed to this Agreement."
                ),
                "UK": (
                    f"Sponsor and Site shall comply with the UK General Data Protection Regulation (UK GDPR) "
                    f"and the Data Protection Act 2018. The Information Commissioner's Office (ICO) shall "
                    f"be the relevant supervisory authority. Any international data transfers shall be "
                    f"governed by UK Standard Contractual Clauses or equivalent adequacy mechanism approved "
                    f"by ICO."
                ),
                "BR": (
                    f"Sponsor and Site shall comply with the Brazilian Lei Geral de Proteção de Dados "
                    f"(LGPD, Law 13.709/2018). Processing shall be conducted on the lawful basis of "
                    f"Article 7(IV) for research and Article 11(II)(b) for sensitive personal data. "
                    f"Sponsor's Data Protection Officer (Encarregado) contact shall be provided. ANPD "
                    f"shall be the relevant supervisory authority."
                ),
            },
            "indemnification": {
                "US": (
                    f"Each party shall indemnify the other against third-party claims arising from its "
                    f"own negligence or willful misconduct. For federal institutions, indemnification "
                    f"shall be subject to the Federal Tort Claims Act and applicable federal regulations."
                ),
            },
            "publication_rights": {
                "US": (
                    f"Sponsor shall have a thirty (30) day period to review publications arising from "
                    f"this trial prior to submission, consistent with ICMJE guidelines. Investigators "
                    f"retain the right to publish their findings following completion of Sponsor review."
                ),
            },
            "language_requirement": {
                "FR": (
                    f"In accordance with the Toubon Law (Loi n° 94-665 du 4 août 1994), the French-language "
                    f"version of this Agreement shall be the legally binding version. The English version "
                    f"is provided for reference and convenience only."
                ),
            },
            "research_governance": {
                "UK": (
                    f"Site shall conduct the trial in accordance with the UK Policy Framework for Health "
                    f"and Social Care Research. Sponsor shall obtain HRA (Health Research Authority) "
                    f"approval prior to Site activation and shall fulfill Sponsor responsibilities under "
                    f"the framework."
                ),
            },
            "subject_compensation": {
                "BR": (
                    f"Subject compensation shall be limited to reasonable expense reimbursement for "
                    f"transportation, meals, and minor incidentals related to study visits, in accordance "
                    f"with CONEP Resolution 466/2012. Payment as inducement to participate is prohibited."
                ),
            },
        }

        text = templates.get(rule.clause_id, {}).get(country)
        if text is None:
            text = (
                f"For activities conducted at the {country}-based Site, this clause shall be modified "
                f"per {rule.legal_basis}. {rule.guidance[:200]}"
            )
        return text


    def _fake_regulatory_response(self, context: dict) -> dict:
        """Construct a realistic fake response for the Regulatory Agent."""
        from app.utils.regulatory_rules import get_regulatory_playbook

        country = context.get("country", "US")
        playbook = get_regulatory_playbook()
        rule = playbook.get_rule(country)

        if rule is None:
            return {
                "country": country,
                "authority": "Local Authority",
                "submission_type": "Clinical Trial Application",
                "status": "amber",
                "timeline_days": 60,
                "checklist": [],
                "submission_notes": f"No specific guidance available for {country}",
                "risks_identified": [],
            }

        status_map = {"low": "green", "medium": "green", "high": "amber"}
        status = status_map.get(rule.complexity, "amber")

        checklist = []
        for item in rule.checklist_items:
            item_status = "in_progress" if any(
                keyword in item.lower()
                for keyword in ["pre-submission", "in parallel", "consultation"]
            ) else "ready"
            checklist.append({"item": item, "status": item_status, "notes": ""})

        risks: list[str] = []
        if rule.complexity == "high":
            if country == "JP":
                risks = [
                    "PMDA pre-submission consultation must be scheduled 60-90 days before formal filing",
                    "Japanese translation of clinical documents adds 2-3 weeks to timeline",
                    "Foreign Manufacturer Accreditation must be obtained before IMP import",
                ]
            elif country == "BR":
                risks = [
                    "CONEP parallel review can add 2-3 weeks if review queries arise",
                    "Portuguese translation of all patient-facing materials required",
                    "Tax registration documentation can delay submission acceptance",
                ]

        return {
            "country": country,
            "authority": rule.authority,
            "submission_type": rule.submission_type,
            "status": status,
            "timeline_days": rule.timeline_days,
            "checklist": checklist,
            "submission_notes": rule.special_requirements,
            "risks_identified": risks,
        }

    def _fake_irb_response(self, context: dict) -> dict:
        """Construct a realistic fake response for the IRB Agent."""
        from app.utils.irb_rules import get_irb_playbook

        country = context.get("country", "US")
        indication = context.get("protocol_indication", "oncology")
        playbook = get_irb_playbook()
        rule = playbook.get_rule(country)

        if rule is None:
            return {
                "country": country,
                "languages_required": ["en"],
                "typical_approval_days": 14,
                "status": "draft",
                "ethics_body": "Local Ethics Committee",
                "icf_drafts": [],
                "cultural_notes": "",
            }

        icf_drafts = [
            self._fake_icf_sections(country, lang, indication, rule)
            for lang in rule.languages_required
        ]

        cultural_notes = ""
        if country == "JP":
            cultural_notes = (
                "Japanese ICFs require cultural adaptation beyond literal translation. "
                "Family involvement in patient decisions is culturally expected. "
                "Indirect language for serious risks is preferred. "
                "Reference Japanese Clinical Trial Act Article 20 no-fault compensation framework."
            )
        elif country == "BR":
            cultural_notes = (
                "Brazilian Portuguese ICFs should target ensino fundamental reading level. "
                "CONEP standardized format must be followed exactly. "
                "Subject compensation limited to expense reimbursement only (no inducement)."
            )
        elif country == "FR":
            cultural_notes = (
                "French version is the legally binding version per Toubon Law. "
                "Patient-facing language should be at 4ème (8th grade French) reading level."
            )

        return {
            "country": country,
            "languages_required": rule.languages_required,
            "typical_approval_days": rule.typical_approval_days,
            "status": rule.submission_status,
            "ethics_body": rule.ethics_body,
            "icf_drafts": icf_drafts,
            "cultural_notes": cultural_notes,
        }

    def _fake_icf_sections(self, country: str, language: str, indication: str, rule) -> dict:
        """Generate realistic ICF section drafts for a specific country/language."""
        lang_status = "ready" if language == "en" else (
            "draft" if rule.submission_status == "ready" else rule.submission_status
        )

        sections = {
            "study_title": self._icf_text(
                language,
                "A Phase III Trial of Pembrolizumab in Patients with PD-L1-Expressing NSCLC",
            ),
            "purpose": self._icf_text(language, (
                "You are being invited to participate in a research study to compare the "
                "effectiveness of pembrolizumab plus standard chemotherapy versus placebo "
                "plus standard chemotherapy in patients with advanced non-small cell lung "
                "cancer that has high PD-L1 expression."
            )),
            "procedures": self._icf_text(language, (
                "If you agree to participate, you will undergo screening visits (1-2 visits), "
                "be randomly assigned to one of two treatment groups, receive study treatment "
                "every 3 weeks for up to 18 months, and attend follow-up visits for up to "
                "24 months after treatment ends."
            )),
            "risks": self._icf_text(language, (
                "Common side effects of pembrolizumab may include fatigue, decreased appetite, "
                "diarrhea, nausea, itching, and rash. Less common but serious side effects "
                "include immune-related conditions affecting the lungs, liver, intestines, "
                "and other organs."
            )),
            "benefits": self._icf_text(language, (
                "You may or may not benefit from participating in this study. The information "
                "learned may help other patients with similar conditions in the future."
            )),
            "confidentiality": self._icf_text(language, (
                "Your participation will be kept confidential. Study records will be identified "
                "by a code, not your name."
            )),
            "voluntary_participation": self._icf_text(language, (
                "Your participation is entirely voluntary. You can withdraw at any time without "
                "affecting your medical care."
            )),
            "contact_info": self._icf_text(language, (
                f"For questions about the study, contact the Principal Investigator at this site. "
                f"For questions about your rights, contact the {rule.ethics_body}."
            )),
            "special_provisions": self._special_provisions_for(country, language, rule),
        }

        return {"language": language, "status": lang_status, "sections": sections}

    def _icf_text(self, language: str, english_text: str) -> str:
        if language == "en":
            return english_text
        return f"[{language.upper()} TRANSLATION] {english_text}"

    def _special_provisions_for(self, country: str, language: str, rule) -> str:
        if country == "JP":
            return self._icf_text(language, (
                "Per Japanese Clinical Trial Act Article 20, the sponsor maintains no-fault subject "
                "injury compensation coverage. Detailed coverage terms are available from the "
                "principal investigator. This study is conducted in accordance with the Japanese "
                "Clinical Trial Act and Ministry of Health ordinances."
            ))
        elif country == "BR":
            return self._icf_text(language, (
                "This study has been approved by the Brazilian National Commission of Ethics in "
                "Research (CONEP). You may contact the CEP/CONEP system at any time with questions "
                "about your participation. Subject compensation is limited to reasonable expense "
                "reimbursement per CONEP Resolution 466/2012."
            ))
        elif country in ("DE", "FR"):
            return self._icf_text(language, (
                "Your personal data will be processed in accordance with the EU General Data "
                "Protection Regulation (GDPR). You have the right to access, rectify, or delete "
                "your personal data. Contact the study sponsor's Data Protection Officer for any "
                "data protection inquiries."
            ))
        elif country == "UK":
            return self._icf_text(language, (
                "Your personal data will be processed in accordance with UK GDPR and the Data "
                "Protection Act 2018. The Information Commissioner's Office (ICO) is the relevant "
                "supervisory authority."
            ))
        return ""


class CachedLLMClient(LLMClient):
    """Replays pre-captured LLM responses from cache. Cache miss = error."""

    def __init__(self) -> None:
        from app.utils.llm_cache import get_cache, LLMCacheMiss
        self.cache = get_cache()
        self._LLMCacheMiss = LLMCacheMiss
        self._mock = MockLLMClient(mocks_dir=Path(__file__).parent.parent / "mocks")

    async def complete(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 2.0,
        agent_name: str = "unknown",
        context: dict | None = None,
        **kwargs,
    ) -> str:
        effective_context = context if context is not None else mock_context
        key = self.cache.make_key(agent_name, prompt, effective_context)
        cached = self.cache.get(key)
        if cached is None:
            raise self._LLMCacheMiss(
                f"No cached response for agent={agent_name}. "
                f"Run pre-cache script (LLM_MODE=live) to populate the cache. "
                f"Key prefix: {key[:8]}..."
            )
        return cached["response"]

    async def stream(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 3.0,
        **kwargs,
    ) -> AsyncIterator[str]:
        async for chunk in self._mock.stream(
            prompt, mock_file=mock_file, mock_context=mock_context,
            latency_seconds=latency_seconds, **kwargs
        ):
            yield chunk


class LiveLLMClient(LLMClient):
    """Real-time Azure OpenAI calls. Writes to cache after each call."""

    def __init__(self) -> None:
        from app.utils.llm_cache import get_cache
        self.cache = get_cache()
        self._mock = MockLLMClient(mocks_dir=Path(__file__).parent.parent / "mocks")

    async def complete(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 2.0,
        agent_name: str = "unknown",
        context: dict | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs,
    ) -> str:
        from openai import AsyncAzureOpenAI

        client = AsyncAzureOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
        )

        response = await client.chat.completions.create(
            model=os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o"),
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )

        result = response.choices[0].message.content or ""

        effective_context = context if context is not None else mock_context
        key = self.cache.make_key(agent_name, prompt, effective_context)
        self.cache.set(key, result, metadata={
            "agent": agent_name,
            "prompt_len": len(prompt),
            "context": effective_context,
        })

        return result

    async def stream(
        self,
        prompt: str,
        mock_file: str | None = None,
        mock_context: dict | None = None,
        latency_seconds: float = 3.0,
        **kwargs,
    ) -> AsyncIterator[str]:
        async for chunk in self._mock.stream(
            prompt, mock_file=mock_file, mock_context=mock_context,
            latency_seconds=latency_seconds, **kwargs
        ):
            yield chunk


def get_llm_client() -> LLMClient:
    """Factory that returns the appropriate client based on the current LLM_MODE setting."""
    from app.config import settings, LLMMode

    mode = settings.llm_mode
    if mode == LLMMode.MOCK:
        return MockLLMClient(mocks_dir=Path(__file__).parent.parent / "mocks")
    elif mode == LLMMode.FAKE:
        return FakeLLMClient()
    elif mode == LLMMode.CACHED:
        return CachedLLMClient()
    elif mode == LLMMode.LIVE:
        return LiveLLMClient()
    else:
        return MockLLMClient(mocks_dir=Path(__file__).parent.parent / "mocks")
