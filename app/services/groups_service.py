from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.core.auth import global_role
from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff
from app.repositories import groups_repo, users_repo
from app.schemas.groups import (
    CreateGroupRequest,
    CreateMembershipRequest,
    Group,
    GroupAdministrator,
    Membership,
    MembershipHistorySegment,
    UpdateGroupRequest,
    UpdateMembershipRequest,
)

ROLE_TO_ID = {"GLOBAL_ADMIN": "R01", "MEMBER": "R02", "AUDITOR": "R03", "GROUP_ADMIN": "R04", "SUPERVISOR": "R05", "RECEPTIONIST": "R06"}


def group_to_schema(g: dict, admin_count: int = 0) -> Group:
    return Group(id=g["id_grupo"], name=g["nombre"], description=g["descripcion"], active=bool(g["estado_activo"]), adminCount=admin_count, createdAt=g["fecha_creacion"])


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _period_now():
    now = datetime.now()
    q = (now.month - 1) // 3 + 1
    return f"{now.year}-{q}"


def _map_membership_status(raw: str | None) -> str:
    if not raw:
        return 'ENDED'
    val = raw.lower()
    if val == 'activo':
        return 'ACTIVE'
    if val in ('inactivo', 'suspendido'):
        return 'SUSPENDED'
    return 'ENDED'


def _current_group_role(user: dict | None, membership: dict | None) -> str:
    if not user:
        return 'MEMBER'
    gr = global_role(user)
    if gr == 'GLOBAL_ADMIN':
        return 'GROUP_ADMIN'
    if gr == 'GROUP_ADMIN' and membership and (membership.get("estado") or '').lower() == 'activo':
        return 'GROUP_ADMIN'
    return 'MEMBER'


class GroupsService:
    def __init__(self, db):
        self.db = db

    def list_groups(self, actor, include_inactive=False):
        include = include_inactive or is_global_admin(actor) or is_readonly_staff(actor)
        groups = groups_repo.list_groups(self.db, include_inactive=include)
        return [group_to_schema(g, groups_repo.admin_count(self.db, g["id_grupo"])) for g in groups]

    def create_group(self, actor, payload: CreateGroupRequest):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        gid = f"G-{uuid4().hex[:8].upper()}"
        admin = users_repo.get_user(self.db, payload.initialAdminUserId)
        if not admin:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        group = groups_repo.insert_group(self.db, {
            "id_grupo": gid,
            "nombre": payload.name,
            "descripcion": payload.description,
            "fecha_creacion": _now(),
            "estado_activo": True,
        })
        admin["grupo_trabajo_id_grupo"] = gid
        if global_role(admin) not in {'GLOBAL_ADMIN'}:
            admin["id_rol"] = 'R04'
        users_repo.update_user(self.db, admin)
        groups_repo.upsert_membership(self.db, {
            "id_codgrupo": gid,
            "codigo_usuario": admin["codigo"],
            "estado": 'activo',
            "periodo": _period_now(),
        })
        groups_repo.insert_historico(self.db, {
            "id_historico": f"HM-{uuid4().hex[:12]}",
            "codigo_usuario": admin["codigo"],
            "id_grupo": gid,
            "id_rol": admin["id_rol"],
            "fecha_ingreso": _now(),
            "fecha_fin": None,
            "estado": 'activo',
        })
        return group_to_schema(group, 1 if global_role(admin) == 'GROUP_ADMIN' else 0)

    def get_group(self, group_id: str):
        g = groups_repo.get_group(self.db, group_id)
        if not g:
            raise AppError(404, 'Not Found', 'Grupo no encontrado', 'NOT_FOUND')
        return group_to_schema(g, groups_repo.admin_count(self.db, group_id))

    def patch_group(self, actor, group_id: str, payload: UpdateGroupRequest):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        g = groups_repo.get_group(self.db, group_id)
        if not g:
            raise AppError(404, 'Not Found', 'Grupo no encontrado', 'NOT_FOUND')
        if payload.name is not None:
            g["nombre"] = payload.name
        if payload.description is not None:
            g["descripcion"] = payload.description
        if payload.active is not None:
            g["estado_activo"] = payload.active
        row = groups_repo.update_group(self.db, g)
        return group_to_schema(row, groups_repo.admin_count(self.db, group_id))

    def list_administrators(self, actor, group_id: str, at: datetime | None = None):
        g = groups_repo.get_group(self.db, group_id)
        if not g:
            raise AppError(404, 'Not Found', 'Grupo no encontrado', 'NOT_FOUND')
        if not (is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_member(actor, group_id)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if at is None:
            rows = groups_repo.active_memberships_with_users(self.db, group_id)
            admins = []
            for m in rows:
                u = {"id_rol": m["id_rol"], "codigo": m["codigo"], "nombres": m["nombres"], "apellidos": m["apellidos"]}
                if global_role(u) in ('GROUP_ADMIN', 'GLOBAL_ADMIN'):
                    admins.append(GroupAdministrator(userId=m["codigo"], userName=f"{m['nombres']} {m['apellidos']}", groupRole='GROUP_ADMIN', since=None))
            return admins
        at_cmp = at.replace(tzinfo=None) if at.tzinfo is not None else at
        rows = groups_repo.historico_all_of_group(self.db, group_id)
        admins = []
        for h in rows:
            start = h["fecha_ingreso"]
            if start.tzinfo is not None:
                start = start.replace(tzinfo=None)
            end = h["fecha_fin"]
            if end is not None and end.tzinfo is not None:
                end = end.replace(tzinfo=None)
            if start <= at_cmp and (end is None or end > at_cmp) and h["id_rol"] == 'R04' and h["estado"] == 'activo':
                u = users_repo.get_user(self.db, h["codigo_usuario"])
                if u:
                    admins.append(GroupAdministrator(userId=u["codigo"], userName=f"{u['nombres']} {u['apellidos']}", groupRole='GROUP_ADMIN', since=start))
        return admins

    def _is_group_member(self, user, group_id: str):
        m = groups_repo.get_membership(self.db, group_id, user["codigo"])
        return bool(m and (m["estado"] or '').lower() == 'activo')

    def _is_group_admin_for(self, actor, group_id: str):
        return global_role(actor) == 'GROUP_ADMIN' and self._is_group_member(actor, group_id)

    def list_memberships(self, actor, group_id: str, status: str | None = None):
        if not (is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        rows = groups_repo.list_memberships(self.db, group_id, status=status)
        out = []
        for m in rows:
            u = {"id_rol": m["u_id_rol"]}
            hist = groups_repo.first_historico(self.db, group_id, m["u_codigo"])
            out.append(Membership(
                userId=m["u_codigo"], groupId=group_id,
                groupRole=_current_group_role(u, m),
                status=_map_membership_status(m["estado"]),
                period=m["periodo"],
                fechaIngreso=hist["fecha_ingreso"] if hist else None,
                fechaFin=hist["fecha_fin"] if hist else None,
            ))
        return out

    def create_membership(self, actor, group_id: str, payload: CreateMembershipRequest):
        if not (is_global_admin(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        g = groups_repo.get_group(self.db, group_id)
        if not g or not g["estado_activo"]:
            raise AppError(404, 'Not Found', 'Grupo no encontrado', 'NOT_FOUND')
        u = users_repo.get_user(self.db, payload.userId)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        active = groups_repo.active_memberships_of_user(self.db, u["codigo"])
        if any(m["id_codgrupo"] != group_id for m in active):
            raise AppError(409, 'Conflict', 'Usuario ya tiene membresía activa', 'CONFLICT')
        if payload.groupRole == 'GROUP_ADMIN':
            if groups_repo.admin_count(self.db, group_id) >= 2:
                raise AppError(409, 'Conflict', 'Grupo ya tiene dos administradores', 'CONFLICT')
            if global_role(u) != 'GLOBAL_ADMIN':
                u["id_rol"] = 'R04'
        else:
            if global_role(u) != 'GLOBAL_ADMIN':
                u["id_rol"] = 'R02'
        u["grupo_trabajo_id_grupo"] = group_id
        users_repo.update_user(self.db, u)
        m = groups_repo.upsert_membership(self.db, {
            "id_codgrupo": group_id,
            "codigo_usuario": u["codigo"],
            "estado": 'activo',
            "periodo": payload.period,
        })
        groups_repo.insert_historico(self.db, {
            "id_historico": f"HM-{uuid4().hex[:12]}",
            "codigo_usuario": u["codigo"],
            "id_grupo": group_id,
            "id_rol": u["id_rol"],
            "fecha_ingreso": _now(),
            "fecha_fin": None,
            "estado": 'activo',
        })
        return Membership(userId=u["codigo"], groupId=group_id, groupRole=_current_group_role(u, m), status='ACTIVE', period=m["periodo"], fechaIngreso=_now(), fechaFin=None)

    def get_membership(self, actor, group_id: str, user_id: str):
        if not (actor["codigo"] == user_id or is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        m = groups_repo.get_membership(self.db, group_id, user_id)
        if not m:
            raise AppError(404, 'Not Found', 'Membresía no encontrada', 'NOT_FOUND')
        u = users_repo.get_user(self.db, user_id)
        hist = groups_repo.first_historico(self.db, group_id, user_id)
        return Membership(
            userId=user_id, groupId=group_id,
            groupRole=_current_group_role(u, m) if u else 'MEMBER',
            status=_map_membership_status(m["estado"]),
            period=m["periodo"],
            fechaIngreso=hist["fecha_ingreso"] if hist else None,
            fechaFin=hist["fecha_fin"] if hist else None,
        )

    def patch_membership(self, actor, group_id: str, user_id: str, payload: UpdateMembershipRequest):
        if not (is_global_admin(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        m = groups_repo.get_membership(self.db, group_id, user_id)
        u = users_repo.get_user(self.db, user_id)
        if not m or not u:
            raise AppError(404, 'Not Found', 'Membresía no encontrada', 'NOT_FOUND')
        if _current_group_role(u, m) == 'GROUP_ADMIN' and (payload.status in {'SUSPENDED', 'ENDED', 'INACTIVE'} or payload.groupRole == 'MEMBER'):
            if groups_repo.admin_count(self.db, group_id) <= 1:
                raise AppError(409, 'Conflict', 'No se puede retirar al último administrador', 'CONFLICT')
        if payload.groupRole == 'GROUP_ADMIN':
            if groups_repo.admin_count(self.db, group_id) >= 2 and _current_group_role(u, m) != 'GROUP_ADMIN':
                raise AppError(409, 'Conflict', 'Grupo ya tiene dos administradores', 'CONFLICT')
            if global_role(u) != 'GLOBAL_ADMIN':
                u["id_rol"] = 'R04'
        elif payload.groupRole == 'MEMBER':
            if global_role(u) != 'GLOBAL_ADMIN':
                u["id_rol"] = 'R02'
        if payload.status:
            map_status = {'ACTIVE': 'activo', 'SUSPENDED': 'inactivo', 'ENDED': 'inactivo', 'INACTIVE': 'inactivo'}
            m["estado"] = map_status.get(payload.status, payload.status.lower())
        users_repo.update_user(self.db, u)
        m = groups_repo.update_membership(self.db, m)
        groups_repo.insert_historico(self.db, {
            "id_historico": f"HM-{uuid4().hex[:12]}",
            "codigo_usuario": u["codigo"],
            "id_grupo": group_id,
            "id_rol": u["id_rol"],
            "fecha_ingreso": _now(),
            "fecha_fin": None if m["estado"] == 'activo' else _now(),
            "estado": m["estado"],
        })
        hist = groups_repo.first_historico(self.db, group_id, user_id)
        return Membership(userId=u["codigo"], groupId=group_id, groupRole=_current_group_role(u, m), status=_map_membership_status(m["estado"]), period=m["periodo"], fechaIngreso=hist["fecha_ingreso"] if hist else _now(), fechaFin=None)

    def membership_history(self, actor, group_id: str, user_id: str):
        if not (actor["codigo"] == user_id or is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        rows = groups_repo.historico_of(self.db, group_id, user_id)
        out = []
        for h in rows:
            out.append(MembershipHistorySegment(
                groupRole='GROUP_ADMIN' if h["id_rol"] == 'R04' else 'MEMBER',
                status=_map_membership_status(h["estado"]),
                period=h.get("periodo", '-'),
                fechaIngreso=h["fecha_ingreso"],
                fechaFin=h["fecha_fin"],
            ))
        return out
