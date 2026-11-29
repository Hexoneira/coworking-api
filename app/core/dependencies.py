from fastapi import Depends, Header
from jose import ExpiredSignatureError, JWTError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.security import decode_token
from app.db.session import get_db
from app.modules.auth.repository import AuthRepository


def get_current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_token(token)
    except ExpiredSignatureError:
        raise AppException(401, "Token expirado", "TOKEN_EXPIRED")
    except JWTError:
        raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")
    if payload.get("type") == "2fa_pending":
        raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")
    codigo = payload.get("sub")
    if not codigo:
        raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")
    user = AuthRepository(db).get_by_codigo(codigo)
    if not user or not user.estado_activo:
        raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")
    return user
