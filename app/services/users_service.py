from __future__ import annotations

from datetime import datetime, timezone

from app.core.auth import global_role
from app.core.problem import AppError
from app.core.rbac import can_manage_group, is_global_admin, is_readonly_staff, is_receptionist
from app.core.security import generate_temporary_password, hash_password
from app.repositories import groups_repo, users_repo
from app.repositories.users_repo import UsersRepository
from app.schemas.auth import User
from app.services.sessions import revoke_all_user_sessions, set_password_change_required

ROLE_TO_ID = {v: k for k, v in {
    "R01": "GLOBAL_ADMIN", "R02": "MEMBER", "R03": "AUDITOR", "R04": "GROUP_ADMIN", "R05": "SUPERVISOR", "R06": "RECEPTIONIST"
}.items()}


def _user_created_at(db, user_id: str) -> datetime | None:
    row = users_repo.user_created_at(db, user_id)
    if row and row.tzinfo is None:
        row = row.replace(tzinfo=timezone.utc)
    return row


def user_to_schema(db, u: dict) -> User:
    return User(
        id=u["codigo"],
        documentNumber=u["codigo"],
        firstName=u["nombres"],
        lastName=u["apellidos"],
        email=u["correo"],
        globalRole=global_role(u),
        primaryGroupId=u["grupo_trabajo_id_grupo"],
        active=bool(u["estado_activo"]),
        createdAt=_user_created_at(db, u["codigo"]),
    )


class UsersService:
    def __init__(self, db):
        self.db = db
        self.repo = UsersRepository(db)

    def get_user(self, actor, user_id: str) -> User:
        u = self.repo.get(user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        if is_global_admin(actor) or is_readonly_staff(actor) or actor["codigo"] == user_id:
            return user_to_schema(self.db, u)
        if is_receptionist(actor):
            return user_to_schema(self.db, u)
        raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')

    def list_users(self, actor, query=None, role=None, group_id=None, active=None):
        if not (is_global_admin(actor) or is_readonly_staff(actor)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        role_id = ROLE_TO_ID.get(role, role) if role else None
        users = self.repo.list(query=query, role=role_id, group_id=group_id, active=active)
        return [user_to_schema(self.db, u) for u in users]

    async def create_user(self, actor, payload):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if self.repo.get(payload.documentNumber):
            raise AppError(409, 'Conflict', 'Usuario ya existe', 'CONFLICT')
        if self.repo.by_email(payload.email):
            raise AppError(409, 'Conflict', 'Correo ya existe', 'CONFLICT')
        group = groups_repo.get_group(self.db, payload.primaryGroupId)
        if not group:
            raise AppError(404, 'Not Found', 'Grupo no encontrado', 'NOT_FOUND')
        role_id = ROLE_TO_ID.get(payload.globalRole)
        if not role_id:
            raise AppError(400, 'Validation Error', 'Rol inválido', 'VALIDATION_ERROR', errors=[{'field': 'globalRole', 'message': 'Inválido'}])
        row = self.repo.save({
            "codigo": payload.documentNumber,
            "contrasena": hash_password(payload.temporaryPassword),
            "nombres": payload.firstName,
            "apellidos": payload.lastName,
            "correo": payload.email,
            "totp_secret": 'NOT-USED',
            "estado_activo": True,
            "id_rol": role_id,
            "grupo_trabajo_id_grupo": payload.primaryGroupId,
        })
        if not groups_repo.get_membership(self.db, payload.primaryGroupId, payload.documentNumber):
            groups_repo.upsert_membership(self.db, {
                "id_codgrupo": payload.primaryGroupId,
                "codigo_usuario": payload.documentNumber,
                "estado": 'activo',
                "periodo": '2026-1',
            })
        await set_password_change_required(row["codigo"])
        return user_to_schema(self.db, row)

    def patch_me(self, actor, payload):
        if payload.firstName is not None:
            actor["nombres"] = payload.firstName
        if payload.lastName is not None:
            actor["apellidos"] = payload.lastName
        if payload.email is not None:
            other = self.repo.by_email(payload.email)
            if other and other["codigo"] != actor["codigo"]:
                raise AppError(409, 'Conflict', 'Correo ya existe', 'CONFLICT')
            actor["correo"] = payload.email
        row = self.repo.update(actor)
        return user_to_schema(self.db, row)

    async def patch_user(self, actor, user_id: str, payload):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        u = self.repo.get(user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        if payload.firstName is not None:
            u["nombres"] = payload.firstName
        if payload.lastName is not None:
            u["apellidos"] = payload.lastName
        if payload.email is not None:
            other = self.repo.by_email(payload.email)
            if other and other["codigo"] != u["codigo"]:
                raise AppError(409, 'Conflict', 'Correo ya existe', 'CONFLICT')
            u["correo"] = payload.email
        if payload.globalRole is not None:
            role_id = ROLE_TO_ID.get(payload.globalRole)
            if not role_id:
                raise AppError(400, 'Validation Error', 'Rol inválido', 'VALIDATION_ERROR', errors=[{'field': 'globalRole', 'message': 'Inválido'}])
            u["id_rol"] = role_id
        if payload.primaryGroupId is not None:
            g = groups_repo.get_group(self.db, payload.primaryGroupId)
            if not g:
                raise AppError(404, 'Not Found', 'Grupo no encontrado', 'NOT_FOUND')
            u["grupo_trabajo_id_grupo"] = payload.primaryGroupId
        if payload.active is not None:
            u["estado_activo"] = payload.active
            if not payload.active:
                await revoke_all_user_sessions(u["codigo"])
        row = self.repo.update(u)
        return user_to_schema(self.db, row)

    async def deactivate(self, actor, user_id: str):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        u = self.repo.get(user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        u["estado_activo"] = False
        row = self.repo.update(u)
        await revoke_all_user_sessions(u["codigo"])
        return user_to_schema(self.db, row)

    async def reactivate(self, actor, user_id: str):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        u = self.repo.get(user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        u["estado_activo"] = True
        row = self.repo.update(u)
        return user_to_schema(self.db, row)

    async def password_reset(self, actor, user_id: str):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        u = self.repo.get(user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        temp = generate_temporary_password()
        u["contrasena"] = hash_password(temp)
        self.repo.update(u)
        await set_password_change_required(u["codigo"])
        await revoke_all_user_sessions(u["codigo"])
        return {'temporaryPassword': temp, 'userId': u["codigo"]}

    def get_user_with_details(self, actor, user_id: str):
        """Detalle con 3+ joins y LEFT JOIN para mostrar ceros."""
        from app.schemas.users import UserDetailResponse
        if not (is_global_admin(actor) or is_readonly_staff(actor) or actor["codigo"] == user_id):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        u = self.repo.get(user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        # Información de membresías históricas
        memberships = groups_repo.historico_of(self.db, u["grupo_trabajo_id_grupo"] or "", user_id)
        # Accesos
        accesses = users_repo.list_user_accesses(self.db, user_id) if hasattr(users_repo, 'list_user_accesses') else []
        # Préstamos
        loans = users_repo.list_user_loans(self.db, user_id) if hasattr(users_repo, 'list_user_loans') else []
        return UserDetailResponse(
            user=user_to_schema(self.db, u),
            memberships=[{"role": m.get("id_rol"), "group": m.get("id_grupo"), "from": str(m.get("fecha_ingreso")), "to": str(m.get("fecha_fin")), "status": m.get("estado")} for m in memberships],
            accesses=accesses,
            loans=loans
        )

    async def delete_user(self, actor, user_id: str):
        """Borrar usuario - muestra cuántas filas se afectaron."""
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if actor["codigo"] == user_id:
            raise AppError(400, 'Bad Request', 'No puede borrar a sí mismo', 'CANNOT_DELETE_SELF')
        deleted = self.repo.delete(user_id)
        if not deleted:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        return user_to_schema(self.db, {"codigo": user_id, **actor})
