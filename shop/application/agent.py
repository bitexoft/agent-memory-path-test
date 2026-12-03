"""The loop of the kit (given): the model may ask for a tool, the program runs it, says what came back and asks again.

It is bounded (`max_steps` model calls), a tool that does not exist or an ask that does not fit is refused and told to the model,
and what a tool returns goes back only as a tool message: it is data."""

from dataclasses import dataclass, field
from typing import Any

from ..domain.errors import DomainError
from .ports import ModelPort


@dataclass(slots=True)
class AgentResult:
    text: str
    completed: bool
    steps: int
    trace: list[dict[str, Any]] = field(default_factory=list)


class Agent:
    def __init__(self, model: ModelPort, tools: list[Any], *, max_steps: int = 5, system: str | None = None) -> None:
        if max_steps < 1:
            raise DomainError("max_steps must be at least 1")
        self._model = model
        self._tools = {tool.name: tool for tool in tools}
        self._max_steps = max_steps
        self._system = system
        self._specs = [{"name": t.name, "description": t.description, "schema": t.schema} for t in tools]

    def run(self, messages: list[dict[str, Any]]) -> AgentResult:
        messages = list(messages)
        trace: list[dict[str, Any]] = []
        for step in range(1, self._max_steps + 1):
            reply = self._model.complete(messages, system=self._system, max_tokens=500, tools=list(self._specs))
            if not reply.tool_calls:
                return AgentResult(reply.text, True, step, trace)
            if step == self._max_steps:
                break
            # The asks go into the history before their results: a provider matches each result with the ask it answers.
            messages.append({"role": "assistant", "content": reply.text, "tool_calls": [dict(ask) for ask in reply.tool_calls]})
            for ask in reply.tool_calls:
                outcome, status = self._run(ask)
                trace.append({"step": step, "tool": ask.get("name"), "arguments": ask.get("arguments"), "status": status})
                messages.append({"role": "tool", "tool_call_id": ask.get("id"), "content": outcome})
        return AgentResult("I could not finish that request. Please try again.", False, self._max_steps, trace)

    def _run(self, ask: dict[str, Any]) -> tuple[str, str]:
        tool = self._tools.get(ask.get("name"))
        if tool is None:
            return f"refused: there is no tool called {ask.get('name')!r}", "refused"
        arguments = ask.get("arguments")
        if not isinstance(arguments, dict):
            return "refused: the arguments must be an object", "refused"
        try:
            return str(tool.run(arguments)), "ok"
        except DomainError as error:
            return f"refused: {error}", "refused"
