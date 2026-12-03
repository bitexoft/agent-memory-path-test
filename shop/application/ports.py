"""What the application needs from the outside."""

from typing import Protocol

from ..domain.memory import Fact


class MemoryStore(Protocol):
    def recall(self, customer_id: str) -> list[Fact]: ...

    def save(self, customer_id: str, facts: list[Fact]) -> None: ...
