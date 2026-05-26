"""LLM response cache for demo reliability.

In Cached mode, every LLM call is looked up by a deterministic key.
Cache miss in Cached mode is an explicit error — never silently call Live.
In Live mode, every call also writes to the cache for next time.
"""

import hashlib
import json
from pathlib import Path
from typing import Any, Optional

CACHE_FILE = Path(__file__).parent.parent / "cache" / "llm_responses.json"


class LLMCacheMiss(Exception):
    """Raised in Cached mode when a request has no cached response."""
    pass


class LLMCache:
    def __init__(self, cache_file: Path = CACHE_FILE):
        self.cache_file = cache_file
        self._memory_cache: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if self.cache_file.exists():
            with self.cache_file.open() as f:
                self._memory_cache = json.load(f)
        else:
            self._memory_cache = {}

    def _save(self) -> None:
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        with self.cache_file.open("w") as f:
            json.dump(self._memory_cache, f, indent=2, sort_keys=True)

    @staticmethod
    def make_key(agent: str, prompt: str, context: dict | None = None) -> str:
        """Deterministic cache key from agent name + prompt + context."""
        context_str = json.dumps(context or {}, sort_keys=True)
        key_input = f"{agent}|{prompt}|{context_str}"
        return hashlib.sha256(key_input.encode()).hexdigest()[:32]

    def get(self, key: str) -> Optional[Any]:
        return self._memory_cache.get(key)

    def set(self, key: str, value: Any, metadata: dict | None = None) -> None:
        self._memory_cache[key] = {
            "response": value,
            "metadata": metadata or {},
        }
        self._save()

    def has(self, key: str) -> bool:
        return key in self._memory_cache

    def stats(self) -> dict:
        return {
            "total_entries": len(self._memory_cache),
            "cache_file": str(self.cache_file),
            "file_exists": self.cache_file.exists(),
        }


_cache = LLMCache()


def get_cache() -> LLMCache:
    return _cache
