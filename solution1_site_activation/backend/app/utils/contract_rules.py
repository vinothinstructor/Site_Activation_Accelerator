"""Load and query country-specific contract rules."""

from pathlib import Path

import yaml
from pydantic import BaseModel

RULES_FILE = Path(__file__).parent.parent / "data" / "contract_country_rules.yaml"


class ContractRule(BaseModel):
    clause_id: str
    clause_title: str
    trigger: str
    severity: str
    legal_basis: str
    guidance: str
    playbook_action: str  # "auto_approve" or "escalate"


class CountryRules(BaseModel):
    country: str
    rules: list[ContractRule]


class ContractPlaybook:
    """Loads rules YAML and provides queries."""

    def __init__(self, rules_file: Path = RULES_FILE):
        self.rules_file = rules_file
        self._data: dict[str, CountryRules] = {}
        self._load()

    def _load(self) -> None:
        if not self.rules_file.exists():
            self._data = {}
            return
        with self.rules_file.open() as f:
            raw = yaml.safe_load(f)
        countries = raw.get("countries", {})
        for country_code, country_data in countries.items():
            rules = [ContractRule(**r) for r in country_data.get("rules", [])]
            self._data[country_code] = CountryRules(country=country_code, rules=rules)

    def get_rules_for_country(self, country: str) -> list[ContractRule]:
        return self._data.get(country, CountryRules(country=country, rules=[])).rules

    def get_escalation_rules(self, country: str) -> list[ContractRule]:
        """Rules requiring human review (the ones that fire exceptions)."""
        return [r for r in self.get_rules_for_country(country) if r.playbook_action == "escalate"]

    def get_auto_approve_rules(self, country: str) -> list[ContractRule]:
        """Rules that can be auto-applied without human review."""
        return [r for r in self.get_rules_for_country(country) if r.playbook_action == "auto_approve"]


_playbook = ContractPlaybook()


def get_playbook() -> ContractPlaybook:
    return _playbook
