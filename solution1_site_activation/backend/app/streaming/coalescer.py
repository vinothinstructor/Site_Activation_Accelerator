from __future__ import annotations

import time
from typing import Callable


class ThoughtCoalescer:
    """Buffers token-level chunks; flushes on whitespace boundary or every 50ms."""

    def __init__(self, agent_name: str, emit_fn: Callable[[str, str], None],
                 max_buffer_ms: float = 50):
        self.agent_name = agent_name
        self.emit_fn = emit_fn
        self.max_buffer_ms = max_buffer_ms
        self.buffer = ""
        self.last_flush = time.monotonic()

    def push(self, chunk: str) -> None:
        self.buffer += chunk
        buffer_age_ms = (time.monotonic() - self.last_flush) * 1000
        if " " in chunk or buffer_age_ms > self.max_buffer_ms:
            self._flush()

    def flush_final(self) -> None:
        if self.buffer:
            self._flush()

    def _flush(self) -> None:
        if self.buffer:
            self.emit_fn(self.agent_name, self.buffer)
            self.buffer = ""
            self.last_flush = time.monotonic()
