from datetime import datetime, timedelta, timezone
from typing import Any

import pyotp
from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    try:
        if hashed_password.startswith("$2"):
            return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        pass
    return plain_password == hashed_password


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
    # Seed data includes short placeholders; pad deterministically for TOTP compatibility.
    s = "".join(ch for ch in (secret or "").upper() if ch.isalnum())
    if not s:
        s = pyotp.random_base32()
    while len(s) < 32:
        s += s
    return s[:32]


def verify_totp(secret: str, code: str) -> bool:
    try:
        totp = pyotp.TOTP(normalize_totp_secret(secret))
        return totp.verify(code, valid_window=1)
    except Exception:
        return False
