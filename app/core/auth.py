from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.problem import AppError
from app.db.session import get_db
from app.models.tables import Usuario
from app.services.sessions import get_session, is_password_change_required, validate_csrf


async def get_current_session(request: Request) -> dict:
    sid = request.cookies.get(settings.session_cookie_name)
    if not sid:
        raise AppError(401, "Authentication Required", "Sesión requerida", "AUTHENTICATION_REQUIRED")
    session = await get_session(sid)
    if not session:
        raise AppError(401, "Authentication Required", "Sesión inválida o expirada", "AUTHENTICATION_REQUIRED")
    request.state.session = session
    request.state.session_id = sid
    return session


async def get_current_user(request: Request, session: dict = Depends(get_current_session), db: Session = Depends(get_db)) -> Usuario:
    user = db.get(Usuario, session["user_id"])
    if not user or not user.estado_activo:
        raise AppError(401, "Authentication Required", "Sesión inválida", "AUTHENTICATION_REQUIRED")
    if await is_password_change_required(user.codigo):
        path = request.url.path
        allowed = path.endswith("/auth/session") or path.endswith("/auth/change-password") or path.endswith("/auth/logout")
        if not allowed:
            raise AppError(403, "Password Change Required", "Debe cambiar la contraseña", "PASSWORD_CHANGE_REQUIRED")
    request.state.user = user
    return user


async def require_csrf(request: Request, session: dict = Depends(get_current_session)) -> None:
    header = request.headers.get(settings.csrf_header_name)
    if not validate_csrf(session, header):
        raise AppError(403, "CSRF Validation Failed", "CSRF inválido", "CSRF_VALIDATION_FAILED")


ROLE_MAP = {
    "R01": "GLOBAL_ADMIN",
    "R02": "MEMBER",
    "R03": "AUDITOR",
    "R04": "GROUP_ADMIN",
    "R05": "SUPERVISOR",
    "R06": "RECEPTIONIST",
}


def global_role(user: Usuario) -> str:
    return ROLE_MAP.get(user.id_rol, user.id_rol)
