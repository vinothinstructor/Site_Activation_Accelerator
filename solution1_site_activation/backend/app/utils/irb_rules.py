"""Load and query country-specific IRB / ICF rules."""

from pathlib import Path

import yaml
from pydantic import BaseModel

RULES_FILE = Path(__file__).parent.parent / "data" / "irb_country_rules.yaml"


class IRBCountryRule(BaseModel):
    country: str
    languages_required: list[str]
    typical_approval_days: int
    submission_status: str  # ready | draft | pending
    ethics_body: str
    regulatory_framework: str
    special_provisions: str


class IRBPlaybook:
    def __init__(self, rules_file: Path = RULES_FILE):
        self.rules_file = rules_file
        self._data: dict[str, IRBCountryRule] = {}
        self._load()

    def _load(self) -> None:
        if not self.rules_file.exists():
            self._data = {}
            return
        with self.rules_file.open() as f:
            raw = yaml.safe_load(f)
        countries = raw.get("countries", {})
        for country_code, country_data in countries.items():
            self._data[country_code] = IRBCountryRule(
                country=country_code, **country_data
            )

    def get_rule(self, country: str) -> IRBCountryRule | None:
        return self._data.get(country)

    def get_all_countries(self) -> list[str]:
        return sorted(self._data.keys())


_playbook = IRBPlaybook()


def get_irb_playbook() -> IRBPlaybook:
    return _playbook
