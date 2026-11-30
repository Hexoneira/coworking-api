from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import bindparam, text

from app.core.redis import close_redis, get_redis
from app.db.session import SessionLocal

# Sufijos generados por las dos corridas del smoke de integración.
SMOKE_SUFFIXES = ("3c484d07", "ff76f091")
SENTINEL = ["__none__"]


def _ids(db, sql: str, **params):
    stmt = text(sql)
    for name, value in params.items():
        stmt = stmt.bindparams(bindparam(name, expanding=True))
    return [row[0] for row in db.execute(stmt, {k: v or SENTINEL for k, v in params.items()}).fetchall()]


def _delete(db, table: str, column: str, ids: list[str]) -> int:
    if not ids:
        return 0
    stmt = text(f'DELETE FROM "{table}" WHERE "{column}" IN :ids').bindparams(bindparam("ids", expanding=True))
    return db.execute(stmt, {"ids": ids}).rowcount


def _delete_where(db, table: str, where: str, params: dict) -> int:
    stmt = text(f'DELETE FROM "{table}" WHERE {where}')
    for name in params:
        stmt = stmt.bindparams(bindparam(name, expanding=True))
    return db.execute(stmt, {k: v or SENTINEL for k, v in params.items()}).rowcount


async def _cleanup_redis() -> int:
    r = get_redis()
    removed = 0
    async for key in r.scan_iter(match="idempotency:*", count=500):
        if any(suffix in key for suffix in SMOKE_SUFFIXES):
            await r.delete(key)
            removed += 1
    await close_redis()
    return removed


async def main() -> None:
    parser = argparse.ArgumentParser(description="Elimina los datos creados por el smoke de integración v1")
    parser.add_argument("--apply", action="store_true", help="Ejecuta el borrado. Sin esto solo muestra el plan.")
    args = parser.parse_args()

    with SessionLocal() as db:
        user_ids = _ids(db, 'SELECT codigo FROM "Usuario" WHERE codigo LIKE \'SMOKEU-%\'')
        group_ids = _ids(db, 'SELECT id_grupo FROM "GrupoTrabajo" WHERE nombre LIKE \'SMOKE-G-%\'')
        category_ids = _ids(
            db,
            'SELECT id_categoria FROM "CategoriaObjeto" '
            'WHERE nombre LIKE \'SMOKE-C-%\' OR (nombre = \'otro\' AND descripcion = \'otro\')',
        )
        object_ids = _ids(db, 'SELECT id_elemento FROM "Elemento" WHERE nombre LIKE \'SMOKE-O-%\'')
        space_ids = _ids(db, 'SELECT id_espacio FROM "Espacio" WHERE nombre LIKE \'SMOKE-S-%\'')
        guest_ids = _ids(db, 'SELECT codigo FROM "Externo" WHERE codigo LIKE \'SMOKEG-%\'')
        visit_ids = _ids(
            db,
            'SELECT id_invitacion FROM "Visita" '
            'WHERE id_usuario_anfitrion IN :uids OR id_externo IN :gids OR id_espacio IN :sids',
            uids=user_ids, gids=guest_ids, sids=space_ids,
        )
        loan_ids = _ids(
            db,
            'SELECT id_prestamo FROM "Prestamo" '
            'WHERE id_usuario_solicitante IN :uids OR id_elemento IN :oids',
            uids=user_ids, oids=object_ids,
        )
        reservation_ids = _ids(
            db,
            'SELECT id_reserva FROM "ReservaEspacio" '
            'WHERE id_usuario IN :uids OR id_espacio IN :sids',
            uids=user_ids, sids=space_ids,
        )
        incident_ids = _ids(
            db,
            'SELECT id_multa FROM "Incidente" '
            'WHERE id_usuario IN :uids OR id_prestamo_relacionado IN :lids '
            'OR id_visita_relacionada IN :vids OR id_elemento_involucrado IN :oids '
            'OR id_espacio_involucrado IN :sids OR descripcion LIKE \'smoke%\'',
            uids=user_ids, lids=loan_ids, vids=visit_ids, oids=object_ids, sids=space_ids,
        )
        access_ids = _ids(
            db,
            'SELECT id_acceso FROM "AccesoMiembro" '
            "WHERE codigo_usuario IN :uids OR (id_acceso ~ '^A-[0-9A-F]{12}$' "
            "AND fecha_hora_ingreso >= '2026-11-30')",
            uids=user_ids,
        )

        plan = {
            "usuarios": user_ids,
            "grupos": group_ids,
            "categorias": category_ids,
            "objetos": object_ids,
            "espacios": space_ids,
            "invitados": guest_ids,
            "visitas": visit_ids,
            "prestamos": loan_ids,
            "reservas": reservation_ids,
            "incidentes": incident_ids,
            "accesos": access_ids,
        }
        print("PLAN DE LIMPIEZA")
        for name, ids in plan.items():
            print(f"  {name:12} {len(ids):3}  {', '.join(ids[:5])}{' ...' if len(ids) > 5 else ''}")

        if not args.apply:
            print("\nDRY RUN. No se borró nada. Para aplicar: --apply")
            return

        deleted = {
            "reservation_reason": _delete(db, "reservation_reason", "reservation_id", reservation_ids),
            "invitation_meta": _delete(db, "invitation_meta", "invitation_id", visit_ids),
            "HistorialEstadoObjeto": _delete_where(
                db,
                "HistorialEstadoObjeto",
                'id_objeto IN :oids OR id_usuario_reporta IN :uids',
                {"oids": object_ids, "uids": user_ids},
            ),
            "Incidente": _delete(db, "Incidente", "id_multa", incident_ids),
            "Prestamo": _delete(db, "Prestamo", "id_prestamo", loan_ids),
            "ReservaEspacio": _delete(db, "ReservaEspacio", "id_reserva", reservation_ids),
            "Visita": _delete(db, "Visita", "id_invitacion", visit_ids),
            "AccesoMiembro": _delete(db, "AccesoMiembro", "id_acceso", access_ids),
            "HistoricoMembresia": _delete_where(
                db,
                "HistoricoMembresia",
                'codigo_usuario IN :uids OR id_grupo IN :gids',
                {"uids": user_ids, "gids": group_ids},
            ),
            "Membresia_Grupo": _delete_where(
                db,
                "Membresia_Grupo",
                'codigo_usuario IN :uids OR id_codgrupo IN :gids',
                {"uids": user_ids, "gids": group_ids},
            ),
            "Elemento": _delete(db, "Elemento", "id_elemento", object_ids),
            "Espacio": _delete(db, "Espacio", "id_espacio", space_ids),
            "Externo": _delete(db, "Externo", "codigo", guest_ids),
            "GrupoTrabajo": _delete(db, "GrupoTrabajo", "id_grupo", group_ids),
            "Usuario": _delete(db, "Usuario", "codigo", user_ids),
            "CategoriaObjeto": _delete(db, "CategoriaObjeto", "id_categoria", category_ids),
        }
        db.commit()
        print("\nBORRADO")
        for table, count in deleted.items():
            print(f"  {table:24} {count}")
        redis_removed = await _cleanup_redis()
        print(f"  idempotency keys Redis   {redis_removed}")


if __name__ == "__main__":
    asyncio.run(main())
