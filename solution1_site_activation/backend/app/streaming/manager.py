from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ActivationContext:
    """Everything tied to a single activation's lifecycle."""
    activation_id: str
    state: dict
    status: str = "running"
    queue: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=500))
    connected_clients: int = 0
    task: Optional[asyncio.Task] = None
    activation_completed_emitted: bool = False
    error: Optional[str] = None


class ActivationManager:
    """Owns all active and recently-completed activations."""

    def __init__(self):
        self._activations: dict[str, ActivationContext] = {}

    def create(self, activation_id: str, initial_state: dict) -> ActivationContext:
        ctx = ActivationContext(activation_id=activation_id, state=initial_state)
        self._activations[activation_id] = ctx
        return ctx

    def get(self, activation_id: str) -> Optional[ActivationContext]:
        return self._activations.get(activation_id)

    def remove(self, activation_id: str) -> None:
        self._activations.pop(activation_id, None)

    def all(self) -> list[ActivationContext]:
        return list(self._activations.values())
