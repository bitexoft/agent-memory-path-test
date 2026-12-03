"""Remember, forget and recall, one customer at a time."""

from ..domain.memory import Fact, MemoryPolicy
from .ports import MemoryStore


class MemoryService:
    def __init__(self, store: MemoryStore, policy: MemoryPolicy) -> None:
        self._store = store
        self._policy = policy

    def remember(self, customer_id: str, kind: str, key: str, value: str) -> None:
        facts = self._policy.keep(self._store.recall(customer_id), Fact(kind, key, value))
        self._store.save(customer_id, facts)

    def forget(self, customer_id: str, kind: str | None = None, key: str | None = None) -> None:
        facts = self._policy.forget(self._store.recall(customer_id), kind, key)
        self._store.save(customer_id, facts)

    def recall(self, customer_id: str) -> list[Fact]:
        return self._store.recall(customer_id)
