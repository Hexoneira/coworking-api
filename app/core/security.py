from __future__ import annotations

import base64
import hashlib
import secrets
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHash, VerifyMismatchError
from passlib.context import CryptContext

ph = PasswordHasher()
legacy_bcrypt = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    if hashed_password.startswith("$argon2"):
        try:
            return ph.verify(hashed_password, plain_password)
        except (VerifyMismatchError, InvalidHash):
            return False
    if hashed_password.startswith("$2"):
        try:
            return legacy_bcrypt.verify(plain_password, hashed_password)
        except Exception:
            return False
    return False


def needs_rehash(hashed_password: str) -> bool:
    if not hashed_password:
        return True
    if hashed_password.startswith("$argon2"):
        try:
            return ph.check_needs_rehash(hashed_password)
        except Exception:
            return True
    return True


def generate_opaque_token(nbytes: int = 48) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_temporary_password(length: int = 18) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%*+-_"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def constant_time_compare(a: str, b: str) -> bool:
    return secrets.compare_digest((a or "").encode("utf-8"), (b or "").encode("utf-8"))
