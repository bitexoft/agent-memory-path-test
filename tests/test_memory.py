import pytest
from shop.adapters.memory_inmemory import InMemoryStore
from shop.application.memory_service import MemoryService
from shop.domain.errors import DomainError, MemoryFull, SecretLikeValue, UnknownKind
from shop.domain.memory import MemoryPolicy


def service(max_facts=20):
    return MemoryService(InMemoryStore(), MemoryPolicy(max_facts))


def test_a_changed_line_replaces_the_old_one_in_its_place():
    s = service()
    s.remember("c", "order_line", "shirt", "2")
    s.remember("c", "order_line", "mug", "1")
    s.remember("c", "order_line", "shirt", "3")
    assert [(f.key, f.value) for f in s.recall("c")] == [("shirt", "3"), ("mug", "1")]


def test_the_oldest_note_goes_for_room_and_the_order_stays():
    s = service(3)
    s.remember("c", "order_line", "shirt", "1")
    s.remember("c", "delivery_note", "a", "first")
    s.remember("c", "delivery_note", "b", "second")
    s.remember("c", "delivery_note", "c", "third")
    assert [f.key for f in s.recall("c")] == ["shirt", "b", "c"]


def test_only_order_lines_and_full_is_refused():
    s = service(2)
    s.remember("c", "order_line", "a", "1")
    s.remember("c", "order_line", "b", "1")
    with pytest.raises(MemoryFull):
        s.remember("c", "order_line", "c", "1")
    assert len(s.recall("c")) == 2


@pytest.mark.parametrize("kind", ["mood", "", "ORDER_LINE"])
def test_an_unnamed_kind_is_refused(kind):
    with pytest.raises(UnknownKind):
        service().remember("c", kind, "k", "v")


@pytest.mark.parametrize("value", ["4111 1111 1111 1111", "5500-0000-0000-0004", "378282246310005"])
def test_a_card_like_value_is_refused_and_not_kept(value):
    s = service()
    with pytest.raises(SecretLikeValue):
        s.remember("c", "preference", "k", f"pay with {value}")
    assert s.recall("c") == []


@pytest.mark.parametrize("value", ["3", "call 600123456", "postcode 28013"])
def test_a_short_number_is_not_a_card(value):
    s = service()
    s.remember("c", "delivery_note", "k", value)
    assert [f.value for f in s.recall("c")] == [value]


def test_customers_do_not_share_a_memory_and_recall_is_a_copy():
    s = service()
    s.remember("a", "order_line", "shirt", "1")
    s.remember("b", "order_line", "shirt", "9")
    s.recall("a").clear()
    assert [f.value for f in s.recall("a")] == ["1"]
    assert [f.value for f in s.recall("b")] == ["9"]


def test_forgetting_by_kind_and_all():
    s = service()
    s.remember("c", "order_line", "shirt", "1")
    s.remember("c", "preference", "contact", "email")
    s.forget("c", kind="order_line")
    assert [f.kind for f in s.recall("c")] == ["preference"]
    s.forget("c")
    assert s.recall("c") == []
    assert issubclass(UnknownKind, DomainError)
