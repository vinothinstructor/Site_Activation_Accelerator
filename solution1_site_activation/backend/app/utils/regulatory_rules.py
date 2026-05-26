"""Load and query country-specific regulatory rules."""

from pathlib import Path

import yaml
from pydantic import BaseModel

RULES_FILE = Path(__file__).parent.parent / "data" / "regulatory_country_rules.yaml"


class RegulatoryCountryRule(BaseModel):
    country: str
    authority: str
    authority_full: str
    submission_type: str
    submission_type_full: str
    timeline_days: int
    complexity: str  # low | medium | high
    checklist_items: list[str]
    special_requirements: str


class RegulatoryPlaybook:
    def __init__(self, rules_file: Path = RULES_FILE):
        self.rules_file = rules_file
        self._data: dict[str, RegulatoryCountryRule] = {}
        self._load()

    def _load(self) -> None:
        if not self.rules_file.exists():
            self._data = {}
            return
        with self.rules_file.open() as f:
            raw = yaml.safe_load(f)
        countries = raw.get("countries", {})
        for country_code, country_data in countries.items():
            self._data[country_code] = RegulatoryCountryRule(
                country=country_code, **country_data
            )

    def get_rule(self, country: str) -> RegulatoryCountryRule | None:
        return self._data.get(country)

    def get_all_countries(self) -> list[str]:
        return sorted(self._data.keys())

    def get_complexity(self, country: str) -> str:
        rule = self._data.get(country)
        return rule.complexity if rule else "medium"


_playbook = RegulatoryPlaybook()


def get_regulatory_playbook() -> RegulatoryPlaybook:
    return _playbook
