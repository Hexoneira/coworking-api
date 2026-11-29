from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.core.redis import dumps, get_redis, loads
from app.core.security import constant_time_compare, generate_opaque_token, hash_token
from app.core.config import settings

SESSION_PREFIX = "session:"
USER_SESSIONS_PREFIX = "user_sessions:"
CSRF_PREFIX = "csrf:"
PWD_CHANGE_PREFIX = "pwd_change_required:"


@dataclass
class SessionData:
    sid: str
    user_id: str
    csrf_token: str
    created_at: str


async def create_session(user_id: str, requires_password_change: bool = False) -> SessionData:
    r = get_redis()
    sid = generate_opaque_token(48)
    csrf = generate_opaque_token(32)
    now = datetime.now(timezone.utc).isoformat()
    payload = {"sid": sid, "user_id": user_id, "csrf_hash": hash_token(csrf), "created_at": now}
    await r.set(SESSION_PREFIX + hash_token(sid), dumps(payload), ex=settings.session_ttl_seconds)
    await r.sadd(USER_SESSIONS_PREFIX + user_id, hash_token(sid))
    await r.expire(USER_SESSIONS_PREFIX + user_id, settings.session_ttl_seconds)
    if requires_password_change:
        await r.set(PWD_CHANGE_PREFIX + user_id, "1", ex=settings.session_ttl_seconds)
    return SessionData(sid=sid, user_id=user_id, csrf_token=csrf, created_at=now)


async def get_session(sid: str) -> dict | None:
    r = get_redis()
    raw = await r.get(SESSION_PREFIX + hash_token(sid))
    return loads(raw)


async def revoke_session(sid: str) -> None:
    r = get_redis()
    data = await get_session(sid)
    key = SESSION_PREFIX + hash_token(sid)
    await r.delete(key)
    if data:
        await r.srem(USER_SESSIONS_PREFIX + data["user_id"], hash_token(sid))


async def revoke_all_user_sessions(user_id: str) -> None:
    r = get_redis()
    set_key = USER_SESSIONS_PREFIX + user_id
    hashes = await r.smembers(set_key)
    if hashes:
        keys = [SESSION_PREFIX + h for h in hashes]
        await r.delete(*keys)
    await r.delete(set_key)
    await r.delete(PWD_CHANGE_PREFIX + user_id)


async def is_password_change_required(user_id: str) -> bool:
    r = get_redis()
    return bool(await r.exists(PWD_CHANGE_PREFIX + user_id))


async def clear_password_change_required(user_id: str) -> None:
    r = get_redis()
    await r.delete(PWD_CHANGE_PREFIX + user_id)


async def set_password_change_required(user_id: str) -> None:
    r = get_redis()
    await r.set(PWD_CHANGE_PREFIX + user_id, "1", ex=settings.session_ttl_seconds)


def validate_csrf(session: dict, header_value: str | None) -> bool:
    if not header_value:
        return False
    return constant_time_compare(hash_token(header_value), session.get("csrf_hash", ""))
