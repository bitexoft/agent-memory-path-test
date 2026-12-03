"""The two tools that write the memory. The model proposes a write; the policy decides."""

from ..domain.errors import DomainError
from ..domain.memory import KINDS
from .memory_service import MemoryService


class InvalidToolCall(DomainError):
    """The model asked for a write that does not fit the tool."""


def _text(arguments: dict, name: str, required: bool = True) -> str | None:
    value = arguments.get(name)
    if value is None:
        if required:
            raise InvalidToolCall(f"'{name}' is missing")
        return None
    if not isinstance(value, str) or not value.strip():
        raise InvalidToolCall(f"'{name}' must be a non-empty text")
    return value


class RememberTool:
    name = "remember"
    description = "Keep a fact about the customer: an order line, a preference or a delivery note."
    schema = {
        "type": "object",
        "properties": {"kind": {"type": "string", "enum": list(KINDS)}, "key": {"type": "string"}, "value": {"type": "string"}},
        "required": ["kind", "key", "value"],
    }
    capability = "write"

    def __init__(self, memory: MemoryService, customer_id: str) -> None:
        self._memory, self._customer = memory, customer_id

    def run(self, arguments: dict) -> str:
        kind, key, value = _text(arguments, "kind"), _text(arguments, "key"), _text(arguments, "value")
        self._memory.remember(self._customer, kind, key, value)
        return "kept"


class ForgetTool:
    name = "forget"
    description = "Forget facts about the customer: one fact by kind and key, or every fact of a kind."
    schema = {
        "type": "object",
        "properties": {"kind": {"type": "string", "enum": list(KINDS)}, "key": {"type": "string"}},
        "required": ["kind"],
    }
    capability = "write"

    def __init__(self, memory: MemoryService, customer_id: str) -> None:
        self._memory, self._customer = memory, customer_id

    def run(self, arguments: dict) -> str:
        self._memory.forget(self._customer, _text(arguments, "kind"), _text(arguments, "key", required=False))
        return "forgotten"
