from __future__ import annotations

from datetime import datetime

from app.core.problem import AppError
from app.core.rbac import is_global_admin
from app.repositories import addresses_repo, spaces_repo
from app.schemas.spaces import (
    AvailabilityConflict,
    AvailabilityItem,
    AvailabilityResponse,
    CreateSpaceRequest,
    Space,
    UpdateSpaceRequest,
)

TYPE_MAP = {'SALA': 'MEETING_ROOM', 'COW': 'COWORKING'}
USAGE_MAP = {'Reserva': 'RESERVABLE', 'Uso libre': 'FREE_ACCESS'}
USAGE_DB = {'RESERVABLE': 'Reserva', 'FREE_ACCESS': 'Uso libre'}
OP_MAP = {'ESE01': 'OPERATIONAL', 'ESE03': 'MAINTENANCE', 'ESE05': 'INACTIVE', 'DISP': 'OPERATIONAL', 'MANT': 'MAINTENANCE', 'INACT': 'INACTIVE'}
OP_ID = {'OPERATIONAL': 'ESE01', 'MAINTENANCE': 'ESE03', 'INACTIVE': 'ESE05'}


def space_to_schema(s: dict, address=None) -> Space:
    tipo = s.get("tipo_codigo") or s["id_tipo_espacio"]
    est = s.get("estado_codigo") or s["id_estado_espacio"]
    return Space(
        id=s["id_espacio"],
        name=s["nombre"],
        type=TYPE_MAP.get(tipo, 'MEETING_ROOM'),
        capacity=s["capacidad_maxima"],
        usageMode=USAGE_MAP.get(s["modalidad_uso"], 'RESERVABLE'),
        operationalStatus=OP_MAP.get(est, OP_MAP.get(s["id_estado_espacio"], 'OPERATIONAL')),
        locationId=s["id_direccion"],
        address=address,
    )


class SpacesService:
    def __init__(self, db):
        self.db = db

    def list(self, *, type=None, usageMode=None, operationalStatus=None, minCapacity=None):
        rows = spaces_repo.list_spaces(self.db)
        addr_map = addresses_repo.list_addresses_map(self.db)
        out = [space_to_schema(s, addr_map.get(s["id_direccion"])) for s in rows]
        if type:
            out = [s for s in out if s.type == type]
        if usageMode:
            out = [s for s in out if s.usageMode == usageMode]
        if operationalStatus:
            out = [s for s in out if s.operationalStatus == operationalStatus]
        if minCapacity:
            out = [s for s in out if s.capacity >= int(minCapacity)]
        return out

    def create(self, actor, payload: CreateSpaceRequest):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        sid = f"ESP-{__import__('uuid').uuid4().hex[:8].upper()}"
        dir_id = f"DIR-{__import__('uuid').uuid4().hex[:8].upper()}"
        address = addresses_repo.insert_address(self.db, dir_id, payload.address.model_dump())
        row = spaces_repo.insert_space(self.db, {
            "id_espacio": sid,
            "nombre": payload.name,
            "capacidad_maxima": payload.capacity,
            "modalidad_uso": USAGE_DB.get(payload.usageMode, payload.usageMode),
            "id_tipo_espacio": payload.typeId,
            "id_direccion": dir_id,
            "id_estado_espacio": OP_ID.get(payload.operationalStatus, 'ESE01'),
        })
        return space_to_schema(row, address)

    def get(self, space_id: str):
        s = spaces_repo.get_space(self.db, space_id)
        if not s:
            raise AppError(404, 'Not Found', 'Espacio no encontrado', 'NOT_FOUND')
        return space_to_schema(s, addresses_repo.get_address(self.db, s["id_direccion"]))

    def patch(self, actor, space_id: str, payload: UpdateSpaceRequest):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        s = spaces_repo.get_space(self.db, space_id)
        if not s:
            raise AppError(404, 'Not Found', 'Espacio no encontrado', 'NOT_FOUND')
        if payload.name is not None:
            s["nombre"] = payload.name
        if payload.typeId is not None:
            s["id_tipo_espacio"] = payload.typeId
        if payload.capacity is not None:
            s["capacidad_maxima"] = payload.capacity
        if payload.usageMode is not None:
            s["modalidad_uso"] = USAGE_DB.get(payload.usageMode, payload.usageMode)
        if payload.operationalStatus is not None:
            s["id_estado_espacio"] = OP_ID.get(payload.operationalStatus, payload.operationalStatus)
        address = None
        if payload.address is not None:
            address = addresses_repo.update_address(self.db, s["id_direccion"], payload.address.model_dump())
        return space_to_schema(spaces_repo.update_space(self.db, s), address or addresses_repo.get_address(self.db, s["id_direccion"]))

    def availability(self, starts_at: datetime, ends_at: datetime, space_id: str | None = None):
        if ends_at <= starts_at:
            raise AppError(400, 'Validation Error', 'Intervalo inválido', 'VALIDATION_ERROR', errors=[{'field': 'endsAt', 'message': 'Debe ser posterior a startsAt'}])
        start_cmp = starts_at.replace(tzinfo=None)
        end_cmp = ends_at.replace(tzinfo=None)
        spaces = spaces_repo.list_spaces_optional_id(self.db, space_id)
        items = []
        active_states = {'ER01', 'ER03', 'ER04'}
        for s in spaces:
            schema = space_to_schema(s)
            conflicts = []
            for r in spaces_repo.reservations_of_space(self.db, s["id_espacio"]):
                if r["id_estado_reserva"] in active_states and r["fecha_hora_inicio"] < end_cmp and r["fecha_hora_fin"] > start_cmp:
                    conflicts.append(AvailabilityConflict(reservationId=r["id_reserva"], startsAt=r["fecha_hora_inicio"], endsAt=r["fecha_hora_fin"]))
            reason = None
            available = len(conflicts) == 0 and schema.operationalStatus == 'OPERATIONAL'
            if schema.operationalStatus != 'OPERATIONAL':
                reason = 'SPACE_MAINTENANCE' if schema.operationalStatus == 'MAINTENANCE' else 'SPACE_INACTIVE'
            elif conflicts:
                reason = 'RESERVATION_OVERLAP'
            items.append(AvailabilityItem(spaceId=s["id_espacio"], name=s["nombre"], available=available, reason=reason, conflicts=conflicts))
        return AvailabilityResponse(startsAt=starts_at, endsAt=ends_at, items=items)
