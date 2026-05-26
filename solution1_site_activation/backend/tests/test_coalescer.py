"""Unit tests for ThoughtCoalescer (Task 4)."""
import time
import pytest

from app.streaming.coalescer import ThoughtCoalescer


def _make_coalescer(max_buffer_ms: float = 50) -> tuple[ThoughtCoalescer, list[tuple[str, str]]]:
    emitted: list[tuple[str, str]] = []
    def emit_fn(agent_name: str, chunk: str):
        emitted.append((agent_name, chunk))
    return ThoughtCoalescer("test_agent", emit_fn, max_buffer_ms=max_buffer_ms), emitted


def test_coalescer_flushes_on_whitespace():
    coalescer, emitted = _make_coalescer()
    coalescer.push("hello ")
    assert len(emitted) == 1
    assert emitted[0] == ("test_agent", "hello ")


def test_coalescer_buffers_character_chunks():
    coalescer, emitted = _make_coalescer(max_buffer_ms=5000)
    coalescer.push("h")
    coalescer.push("e")
    coalescer.push("l")
    # No whitespace, no timeout → still buffered
    assert len(emitted) == 0
    assert coalescer.buffer == "hel"


def test_coalescer_flushes_on_timeout():
    coalescer, emitted = _make_coalescer(max_buffer_ms=10)
    coalescer.push("tok")
    assert len(emitted) == 0  # no flush yet (no space, hasn't timed out)
    time.sleep(0.02)           # sleep past 10ms threshold
    coalescer.push("en")       # this push should trigger timeout flush
    assert len(emitted) >= 1
    flushed = "".join(chunk for _, chunk in emitted)
    assert "tok" in flushed


def test_coalescer_flush_final_emits_remaining():
    coalescer, emitted = _make_coalescer(max_buffer_ms=5000)
    coalescer.push("leftover")
    assert len(emitted) == 0  # still buffered
    coalescer.flush_final()
    assert len(emitted) == 1
    assert emitted[0] == ("test_agent", "leftover")


def test_coalescer_flush_final_noop_when_empty():
    coalescer, emitted = _make_coalescer()
    coalescer.flush_final()
    assert len(emitted) == 0
