from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session


SENSITIVE_KEYS = {"password", "contrasena", "totp_secret", "token", "qr", "secret", "csrf", "session", "cookie"}


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if any(s in k.lower() for s in SENSITIVE_KEYS):
                out[k] = "[REDACTED]"
            else:
                out[k] = _sanitize(v)
        return out
    if isinstance(value, list):
        return [_sanitize(v) for v in value]
    return value


def audit_log(db: Session, *, request_id: str | None, actor_user_id: str | None, action: str, resource_type: str, resource_id: str | None, status_code: int | None = None, metadata: dict[str, Any] | None = None) -> None:
    db.execute(
        text(
            """
            INSERT INTO audit_log (id, request_id, actor_user_id, action, resource_type, resource_id, status_code, metadata, created_at)
            VALUES (:id, :request_id, :actor_user_id, :action, :resource_type, :resource_id, :status_code, CAST(:metadata AS JSONB), :created_at)
            """
        ),
        {
            "id": f"aud_{uuid4().hex[:24]}",
            "request_id": request_id,
            "actor_user_id": actor_user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "status_code": status_code,
            "metadata": __import__("json").dumps(_sanitize(metadata or {})),
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None),
        },
    )
