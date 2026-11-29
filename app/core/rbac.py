from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, global_role
from app.core.problem import AppError
from app.db.session import get_db
from app.models.tables import MembresiaGrupo, Usuario


def require_roles(*roles: str):
    async def dep(user: Usuario = Depends(get_current_user)):
        if global_role(user) not in roles:
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        return user

    return dep


def require_authenticated(user: Usuario = Depends(get_current_user)):
    return user


def is_global_admin(user: Usuario) -> bool:
    return global_role(user) == "GLOBAL_ADMIN"


def is_group_admin(user: Usuario) -> bool:
    return global_role(user) == "GROUP_ADMIN"


def is_receptionist(user: Usuario) -> bool:
    return global_role(user) == "RECEPTIONIST"


def is_readonly_staff(user: Usuario) -> bool:
    return global_role(user) in {"SUPERVISOR", "AUDITOR"}


def can_manage_group(user: Usuario, group_id: str, db: Session) -> bool:
    if is_global_admin(user):
        return True
    if not is_group_admin(user):
        return False
    m = db.get(MembresiaGrupo, {"id_codgrupo": group_id, "codigo_usuario": user.codigo})
    return bool(m and (m.estado or "").lower() == "activo")


def require_group_manager(group_id: str, user: Usuario, db: Session) -> None:
    if not can_manage_group(user, group_id, db):
        raise AppError(403, "Forbidden", "No autorizado para el grupo", "FORBIDDEN")
