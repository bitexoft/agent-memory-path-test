"""The HTTP face of the agent. Only this module knows FastAPI; the contract is `openapi.yaml`."""

import math
from typing import Any

from fastapi import FastAPI, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..application.memory_service import MemoryService
from ..application.remembering_agent import RememberingAgent
from ..domain.errors import ModelTimeout, ModelUnavailable, RateLimited

PROBLEM = "application/problem+json"
CUSTOMER_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"
# What the document says about an error: the same content type as the real answer.
DOC_MEDIA = PROBLEM


def _errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    return {code: {"description": "A problem document.", "content": {DOC_MEDIA: {"schema": {"type": "object"}}}} for code in codes}


class MessageIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000, pattern=r"\S")


def problem(status: int, title: str, detail: str, headers: dict[str, str] | None = None) -> JSONResponse:
    body = {"type": "about:blank", "title": title, "status": status, "detail": detail}
    return JSONResponse(body, status_code=status, media_type=PROBLEM, headers=headers)


def create_app(agent: RememberingAgent, memory: MemoryService) -> FastAPI:
    app = FastAPI(title="Shop assistant", openapi_url=None, docs_url=None, redoc_url=None)

    @app.post("/v1/customers/{customer_id}/messages", operation_id="sendMessage", responses=_errors(422, 429, 500, 503, 504))
    def send(body: MessageIn, customer_id: str = Path(pattern=CUSTOMER_PATTERN)) -> dict[str, Any]:
        result = agent.reply(customer_id, body.message)
        return {"reply": result.text, "completed": result.completed, "trace": result.trace}

    @app.get("/v1/customers/{customer_id}/memory", operation_id="readMemory", responses=_errors(422, 500))
    def read(customer_id: str = Path(pattern=CUSTOMER_PATTERN)) -> dict[str, Any]:
        facts = memory.recall(customer_id)
        return {"facts": [{"kind": f.kind, "key": f.key, "value": f.value} for f in facts]}

    @app.delete("/v1/customers/{customer_id}/memory", status_code=204, operation_id="forgetCustomer", responses=_errors(422, 500))
    def forget(customer_id: str = Path(pattern=CUSTOMER_PATTERN)) -> Response:
        memory.forget(customer_id)
        return Response(status_code=204)

    # What goes out says what happened in our own words: the text of an exception can hold a provider's message, and that can hold a key.
    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        where = ", ".join(".".join(str(part) for part in error.get("loc", ())) for error in exc.errors())
        return problem(422, "Unprocessable request", f"The request does not fit the contract ({where}).")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        titles = {404: "Not found", 405: "Method not allowed"}
        return problem(exc.status_code, titles.get(exc.status_code, "Error"), "That route or method is not part of the contract.")

    @app.exception_handler(RateLimited)
    async def rate_limited(_: Request, exc: RateLimited) -> JSONResponse:
        headers = {"Retry-After": str(math.ceil(exc.retry_after))} if exc.retry_after else None
        return problem(429, "Too many requests", "The model asked to slow down. Try again later.", headers)

    @app.exception_handler(ModelTimeout)
    async def timeout(_: Request, exc: ModelTimeout) -> JSONResponse:
        return problem(504, "Model timeout", "The model did not answer in time.")

    @app.exception_handler(ModelUnavailable)
    async def unavailable(_: Request, exc: ModelUnavailable) -> JSONResponse:
        return problem(503, "Model unavailable", "The model could not be reached.")

    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception) -> JSONResponse:
        return problem(500, "Internal error", "Something went wrong on our side.")

    return app
