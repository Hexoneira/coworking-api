from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.auth import global_role
from app.core.problem import AppError
from app.core.security import generate_opaque_token, hash_password, needs_rehash, verify_password
from app.models.tables import HistoricoMembresia, MembresiaGrupo, Usuario
from app.schemas.auth import AuthSessionResponse, MembershipSummary, User
from app.services.sessions import (
    clear_password_change_required,
    create_session,
    is_password_change_required,
    revoke_all_user_sessions,
    revoke_session,
    set_password_change_required,
)


def _membership_status(raw: str | None) -> str:
    return "ACTIVE" if (raw or "").lower() == "activo" else "INACTIVE"


def _group_role(global_role_value: str, membership: MembresiaGrupo | None) -> str:
    if global_role_value == "GLOBAL_ADMIN":
        return "GROUP_ADMIN"
    return "GROUP_ADMIN" if global_role_value == "GROUP_ADMIN" else "MEMBER"


def _user_created_at(db: Session, user_id: str):
    from datetime import timezone
    row = db.query(func.min(HistoricoMembresia.fecha_ingreso)).filter(HistoricoMembresia.codigo_usuario == user_id).scalar()
    if row and row.tzinfo is None:
        row = row.replace(tzinfo=timezone.utc)
    return row


def build_session_response(db: Session, user: Usuario, csrf_token: str, requires_password_change: bool) -> AuthSessionResponse:
    memberships = []
    membership = db.get(MembresiaGrupo, {"id_codgrupo": user.grupo_trabajo_id_grupo, "codigo_usuario": user.codigo})
    if user.grupo_trabajo:
        memberships.append(
            MembershipSummary(
                groupId=user.grupo_trabajo.id_grupo,
                groupName=user.grupo_trabajo.nombre,
                groupRole=_group_role(global_role(user), membership),
                status=_membership_status(membership.estado if membership else "activo"),
            )
        )
    return AuthSessionResponse(
        user=User(
            id=user.codigo,
            documentNumber=user.codigo,
            firstName=user.nombres,
            lastName=user.apellidos,
            email=user.correo,
            globalRole=global_role(user),
            primaryGroupId=user.grupo_trabajo_id_grupo,
            active=bool(user.estado_activo),
            createdAt=_user_created_at(db, user.codigo),
        ),
        memberships=memberships,
        requiresPasswordChange=requires_password_change,
        csrfToken=csrf_token,
    )


async def login(db: Session, document_number: str, password: str) -> tuple[AuthSessionResponse, str]:
    user = db.get(Usuario, document_number)
    if not user or not verify_password(password, user.contrasena):
        raise AppError(401, "Invalid Credentials", "Credenciales inválidas", "INVALID_CREDENTIALS")
    if not user.estado_activo:
        raise AppError(403, "Account Inactive", "Cuenta inactiva", "ACCOUNT_INACTIVE")
    if needs_rehash(user.contrasena) and user.contrasena.startswith("$2"):
        user.contrasena = hash_password(password)
        db.add(user)
    pwd_change = await is_password_change_required(user.codigo)
    session = await create_session(user.codigo, requires_password_change=pwd_change)
    return build_session_response(db, user, session.csrf_token, pwd_change), session.sid


async def get_session_response(db: Session, user: Usuario, session: dict, cookie_csrf: str | None = None) -> AuthSessionResponse:
    from app.core.redis import dumps, get_redis
    from app.core.security import hash_token, constant_time_compare
    from app.core.config import settings

    r = get_redis()
    current_hash = session.get("csrf_hash", "")
    if cookie_csrf and constant_time_compare(hash_token(cookie_csrf), current_hash):
        csrf = cookie_csrf
    else:
        csrf = generate_opaque_token(32)
        session["csrf_hash"] = hash_token(csrf)
        await r.set(f"session:{hash_token(session['sid'])}", dumps(session), ex=settings.session_ttl_seconds)
    pwd_change = await is_password_change_required(user.codigo)
    return build_session_response(db, user, csrf, pwd_change)


async def change_password(db: Session, user: Usuario, current_password: str, new_password: str, current_sid: str) -> str:
    if not verify_password(current_password, user.contrasena):
        raise AppError(400, "Validation Error", "Contraseña actual inválida", "VALIDATION_ERROR", errors=[{"field": "currentPassword", "message": "Inválida"}])
    if len(new_password) < 12:
        raise AppError(400, "Validation Error", "Contraseña nueva inválida", "VALIDATION_ERROR", errors=[{"field": "newPassword", "message": "Debe tener al menos 12 caracteres"}])
    user.contrasena = hash_password(new_password)
    db.add(user)
    await clear_password_change_required(user.codigo)
    await revoke_all_user_sessions(user.codigo)
    session = await create_session(user.codigo, requires_password_change=False)
    return session.sid


async def logout(sid: str) -> None:
    await revoke_session(sid)


async def logout_all(db: Session, user: Usuario, password: str) -> None:
    if not verify_password(password, user.contrasena):
        raise AppError(400, "Validation Error", "Contraseña inválida", "VALIDATION_ERROR", errors=[{"field": "password", "message": "Inválida"}])
    await revoke_all_user_sessions(user.codigo)
