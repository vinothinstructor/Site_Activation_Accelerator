from contextvars import ContextVar
from typing import Callable, Optional

_thought_emitter: ContextVar[Optional[Callable[[str, str], None]]] = ContextVar(
    "thought_emitter", default=None
)


class AgentBase:
    agent_name: str  # set by subclasses

    def emit_thought(self, chunk: str) -> None:
        emit = _thought_emitter.get()
        if emit is None:
            return
        emit(self.agent_name, chunk)
