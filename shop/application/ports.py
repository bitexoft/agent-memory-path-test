"""What the application needs from the outside. `ModelPort` and `ModelReply` are part of the kit: they are given."""

from dataclasses import dataclass
from typing import Any, Protocol

from ..domain.memory import Fact


class MemoryStore(Protocol):
    def recall(self, customer_id: str) -> list[Fact]: ...

    def save(self, customer_id: str, facts: list[Fact]) -> None: ...


@dataclass(frozen=True, slots=True)
class ModelReply:
    """What a model answers: some text, or asks for tools, each `{"id", "name", "arguments"}`."""

    text: str = ""
    tool_calls: tuple[dict[str, Any], ...] = ()


class ModelPort(Protocol):
    def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        system: str | None = None,
        max_tokens: int = 512,
        tools: list[dict[str, Any]] | None = None,
    ) -> ModelReply: ...
