from pathlib import Path
from typing import Any

import yaml

_DATA_DIR = Path(__file__).parent.parent / "data"
_sites_cache: list[dict[str, Any]] | None = None


def load_sites() -> list[dict[str, Any]]:
    global _sites_cache
    if _sites_cache is None:
        with open(_DATA_DIR / "sites.yaml") as f:
            _sites_cache = yaml.safe_load(f)
    return _sites_cache


def load_demo_protocol() -> str:
    with open(_DATA_DIR / "demo_protocol.md") as f:
        return f.read()
