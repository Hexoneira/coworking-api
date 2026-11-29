from __future__ import annotations

from contextvars import ContextVar
from uuid import uuid4

from fastapi import Request

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")


def get_request_id(request: Request | None = None) -> str:
    if request is not None:
        rid = getattr(request.state, "request_id", None)
        if rid:
            return str(rid)
    rid = request_id_ctx.get()
    return rid or f"req_{uuid4().hex}"


def set_request_id(request: Request, request_id: str) -> None:
    request.state.request_id = request_id
    request_id_ctx.set(request_id)
