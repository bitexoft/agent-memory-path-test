"""A store that keeps facts in a dictionary, one list per customer."""

from ..domain.memory import Fact


class InMemoryStore:
    def __init__(self) -> None:
        self._by_customer: dict[str, list[Fact]] = {}

    def recall(self, customer_id: str) -> list[Fact]:
        return list(self._by_customer.get(customer_id, []))

    def save(self, customer_id: str, facts: list[Fact]) -> None:
        self._by_customer[customer_id] = list(facts)
