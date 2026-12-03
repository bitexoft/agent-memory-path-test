"""What a shop assistant keeps about a customer, as a pure policy (no I/O, no model)."""

import re
from dataclasses import dataclass

from .errors import MemoryFull, SecretLikeValue, UnknownKind

KINDS = ("order_line", "preference", "delivery_note")
OPEN_ORDER = "order_line"
# 13 to 19 digits, with single spaces or dashes between them: a card number, not a quantity or a postcode.
CARD_LIKE = re.compile(r"(?<![\d])(?:\d[ -]?){12,18}\d(?![\d])")


@dataclass(frozen=True, slots=True)
class Fact:
    kind: str
    key: str
    value: str


class MemoryPolicy:
    """The rules are here and only here: the service and the store only call them."""

    def __init__(self, max_facts: int = 20) -> None:
        self.max_facts = max_facts

    def check(self, fact: Fact) -> None:
        if fact.kind not in KINDS:
            raise UnknownKind(f"'{fact.kind}' is not a kind the memory keeps; the kinds are {', '.join(KINDS)}")
        if CARD_LIKE.search(fact.value):
            raise SecretLikeValue("that value looks like a card number; it is not kept")

    def keep(self, facts: list[Fact], new: Fact) -> list[Fact]:
        """The facts after `new` is kept: a fact with the same kind and key replaces the old one in its place; if the
        memory is full the oldest fact that is not on the open order is dropped to make room."""
        self.check(new)
        kept = list(facts)
        for index, fact in enumerate(kept):
            if (fact.kind, fact.key) == (new.kind, new.key):
                kept[index] = new
                return kept
        if len(kept) >= self.max_facts:
            droppable = next((i for i, fact in enumerate(kept) if fact.kind != OPEN_ORDER), None)
            if droppable is None:
                raise MemoryFull("the memory is full of open-order lines; nothing can be dropped for room")
            del kept[droppable]
        kept.append(new)
        return kept

    def forget(self, facts: list[Fact], kind: str | None = None, key: str | None = None) -> list[Fact]:
        return [
            fact
            for fact in facts
            if not ((kind is None or fact.kind == kind) and (key is None or fact.key == key))
        ]
