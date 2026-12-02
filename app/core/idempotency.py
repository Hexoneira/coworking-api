from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from app.core.problem import AppError
from app.core.redis import dumps, get_redis, loads

IDEMPOTENCY_PREFIX = "idempotency:"
IDEMPOTENCY_TTL = 24 * 3600


def _body_hash(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


async def begin_idempotent_request(request: Request, actor: str, operation: str) -> dict | None:
    key = request.headers.get("Idempotency-Key", "").strip()
    if not key:
        raise AppError(400, "Validation Error", "Idempotency-Key requerido", "VALIDATION_ERROR", errors=[{"field": "Idempotency-Key", "message": "Requerido"}])
    raw = await request.body()
    bh = _body_hash(raw)
    scope = f"{IDEMPOTENCY_PREFIX}{actor}:{operation}:{key}"
    r = get_redis()
    existing = loads(await r.get(scope))
    if existing:
        if existing.get("body_hash") != bh:
            raise AppError(409, "Conflict", "Idempotency-Key reutilizada con cuerpo distinto", "IDEMPOTENCY_KEY_REUSED")
        return existing
    # claim
    claimed = await r.set(scope, dumps({"status": "pending", "body_hash": bh}), ex=IDEMPOTENCY_TTL, nx=True)
    if not claimed:
        existing = loads(await r.get(scope))
        if existing and existing.get("body_hash") == bh and existing.get("status") == "done":
            return existing
        if existing and existing.get("body_hash") != bh:
            raise AppError(409, "Conflict", "Idempotency-Key reutilizada con cuerpo distinto", "IDEMPOTENCY_KEY_REUSED")
        raise AppError(409, "Conflict", "Solicitud en progreso", "CONFLICT")
    request.state.idempotency_scope = scope
    request.state.idempotency_body_hash = bh
    return None


async def store_idempotent_response(request: Request, status_code: int, payload: Any) -> None:
    scope = getattr(request.state, "idempotency_scope", None)
    bh = getattr(request.state, "idempotency_body_hash", None)
    if not scope:
        return
    r = get_redis()
    await r.set(scope, dumps({"status": "done", "body_hash": bh, "status_code": status_code, "payload": payload}), ex=IDEMPOTENCY_TTL)


def idempotent_replay(payload: Any, status_code: int = 200) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=payload, headers={"Idempotent-Replay": "true"})
