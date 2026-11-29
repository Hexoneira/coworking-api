from datetime import datetime, timedelta, timezone
from typing import Any

import base64
import re

import pyotp
from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def _allow_legacy_passwords() -> bool:
    return settings.app_env.lower() in {"development", "test", "local"}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    try:
        if hashed_password.startswith("$2"):
            return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False
    if _allow_legacy_passwords():
        return plain_password == hashed_password
    return False


def create_access_token(subject: str, expires_in: int | None = None, extra: dict[str, Any] | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(seconds=expires_in or settings.jwt_expires_in)
    payload: dict[str, Any] = {"sub": subject, "exp": expire}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def normalize_totp_secret(secret: str) -> str:
    """Normalize/validate TOTP secrets.

    Valid Base32 secrets are returned as-is. Invalid legacy seed placeholders are
    deterministically derived into a valid Base32 secret only for dev/test/local
    compatibility; newly generated secrets must be valid Base32.
    """
    raw = (secret or "").strip()
    s = "".join(raw.upper().split())
    if re.fullmatch(r"[A-Z2-7]+", s):
        padding = "=" * ((8 - len(s) % 8) % 8)
        decoded = base64.b32decode(s + padding, casefold=True)
        if len(decoded) >= 10:
            return s
    if _allow_legacy_passwords():
        import hashlib

        digest = hashlib.sha256(raw.encode("utf-8")).digest()
        return base64.b32encode(digest).decode("ascii").rstrip("=")
    raise ValueError("Invalid TOTP secret")


def verify_totp(secret: str, code: str) -> bool:
    try:
        normalized = normalize_totp_secret(secret)
        totp = pyotp.TOTP(normalized)
        return totp.verify(code, valid_window=1)
    except Exception:
        return False
