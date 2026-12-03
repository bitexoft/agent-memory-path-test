from shop.adapters.memory_inmemory import InMemoryStore
from shop.application.memory_service import MemoryService
from shop.application.ports import ModelReply
from shop.application.remembering_agent import RememberingAgent, render
from shop.domain.memory import Fact, MemoryPolicy


class Scripted:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def complete(self, messages, *, system=None, max_tokens=512, tools=None):
        self.requests.append((list(messages), system))
        return self.replies.pop(0)


def agent(*replies):
    service = MemoryService(InMemoryStore(), MemoryPolicy())
    model = Scripted(*replies)
    return RememberingAgent(model, service), service, model


def test_the_memory_block_is_its_own_message_before_the_customer_text():
    a, service, model = agent(ModelReply(text="hi"))
    service.remember("c", "preference", "contact", "email")
    a.reply("c", "hello")
    first, second = model.requests[0][0][:2]
    assert first["content"].startswith("<memory>") and "email" in first["content"]
    assert second["content"] == "hello"


def test_a_valid_remember_call_keeps_a_fact():
    ask = {"id": "1", "name": "remember", "arguments": {"kind": "order_line", "key": "shirt", "value": "2"}}
    a, service, _ = agent(ModelReply(tool_calls=(ask,)), ModelReply(text="done"))
    result = a.reply("c", "two shirts")
    assert [f.key for f in service.recall("c")] == ["shirt"]
    assert result.trace[0]["status"] == "ok"


def test_text_alone_keeps_nothing():
    a, service, _ = agent(ModelReply(text="I will remember: order line shirt"))
    a.reply("c", "hello")
    assert service.recall("c") == []


def test_an_empty_memory_still_has_a_block():
    assert render([]) == "<memory>\n</memory>"
    assert render([Fact("preference", "k", "v")]).count("\n") == 2
