from fastapi.testclient import TestClient
from shop.adapters.fastapi_web import create_app
from shop.adapters.memory_inmemory import InMemoryStore
from shop.application.memory_service import MemoryService
from shop.application.ports import ModelReply
from shop.application.remembering_agent import RememberingAgent
from shop.domain.memory import MemoryPolicy


class Fixed:
    def complete(self, messages, *, system=None, max_tokens=512, tools=None):
        return ModelReply(text="hello")


def client():
    memory = MemoryService(InMemoryStore(), MemoryPolicy())
    return TestClient(create_app(RememberingAgent(Fixed(), memory), memory)), memory


def test_a_message_gets_a_reply():
    c, _ = client()
    response = c.post("/v1/customers/ana/messages", json={"message": "hi"})
    assert response.status_code == 200 and response.json()["reply"] == "hello"


def test_delete_forgets_and_answers_204():
    c, memory = client()
    memory.remember("ana", "preference", "contact", "email")
    assert c.delete("/v1/customers/ana/memory").status_code == 204
    assert c.get("/v1/customers/ana/memory").json() == {"facts": []}


def test_a_bad_body_is_a_problem_document():
    c, _ = client()
    response = c.post("/v1/customers/ana/messages", json={})
    assert response.status_code == 422 and response.headers["content-type"].startswith("application/problem+json")
