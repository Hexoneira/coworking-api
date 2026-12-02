from __future__ import annotations

import argparse
import asyncio

from app.core.redis import close_redis, get_redis
from app.db.connection import connect, execute, fetch_all

# Sufijos generados por las corridas del smoke de integración v1.
SMOKE_SUFFIXES = ("3c484d07", "ff76f091")


def _ids(conn, sql: str, **params) -> list[str]:
    return [r[0] for r in fetch_all(conn, sql, params)]


def _delete(conn, table: str, column: str, ids: list[str]) -> int:
    if not ids:
        return 0
    return execute(conn, f'DELETE FROM "{table}" WHERE "{column}" = ANY(%(ids)s)', {"ids": ids})


def _delete_where(conn, table: str, where: str, params: dict) -> int:
    return execute(conn, f'DELETE FROM "{table}" WHERE {where}', params)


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

    conn = connect()
    try:
        user_ids = _ids(conn, 'SELECT codigo FROM "Usuario" WHERE codigo LIKE %(pat)s', {"pat": "SMOKEU-%"})
        group_ids = _ids(conn, 'SELECT id_grupo FROM "GrupoTrabajo" WHERE nombre LIKE %(pat)s', {"pat": "SMOKE-G-%"})
        category_ids = _ids(
            conn,
            'SELECT id_categoria FROM "CategoriaObjeto" WHERE nombre LIKE %(pat)s OR (nombre = %(n)s AND descripcion = %(d)s)',
            {"pat": "SMOKE-C-%", "n": "otro", "d": "otro"},
        )
        object_ids = _ids(conn, 'SELECT id_elemento FROM "Elemento" WHERE nombre LIKE %(pat)s', {"pat": "SMOKE-O-%"})
        space_ids = _ids(conn, 'SELECT id_espacio FROM "Espacio" WHERE nombre LIKE %(pat)s', {"pat": "SMOKE-S-%"})
        guest_ids = _ids(conn, 'SELECT codigo FROM "Externo" WHERE codigo LIKE %(pat)s', {"pat": "SMOKEG-%"})
        visit_ids = _ids(
            conn,
            'SELECT id_invitacion FROM "Visita" WHERE id_usuario_anfitrion = ANY(%(uids)s) OR id_externo = ANY(%(gids)s) OR id_espacio = ANY(%(sids)s)',
            {"uids": user_ids or ["__none__"], "gids": guest_ids or ["__none__"], "sids": space_ids or ["__none__"]},
        )
        loan_ids = _ids(
            conn,
            'SELECT id_prestamo FROM "Prestamo" WHERE id_usuario_solicitante = ANY(%(uids)s) OR id_elemento = ANY(%(oids)s)',
            {"uids": user_ids or ["__none__"], "oids": object_ids or ["__none__"]},
        )
        reservation_ids = _ids(
            conn,
            'SELECT id_reserva FROM "ReservaEspacio" WHERE id_usuario = ANY(%(uids)s) OR id_espacio = ANY(%(sids)s)',
            {"uids": user_ids or ["__none__"], "sids": space_ids or ["__none__"]},
        )
        incident_ids = _ids(
            conn,
            """SELECT id_multa FROM "Incidente"
               WHERE id_usuario = ANY(%(uids)s) OR id_prestamo_relacionado = ANY(%(lids)s)
                  OR id_visita_relacionada = ANY(%(vids)s) OR id_elemento_involucrado = ANY(%(oids)s)
                  OR id_espacio_involucrado = ANY(%(sids)s) OR descripcion LIKE %(desc)s""",
            {"uids": user_ids or ["__none__"], "lids": loan_ids or ["__none__"], "vids": visit_ids or ["__none__"],
             "oids": object_ids or ["__none__"], "sids": space_ids or ["__none__"], "desc": "smoke%"},
        )
        access_ids = _ids(
            conn,
            'SELECT id_acceso FROM "AccesoMiembro" WHERE codigo_usuario = ANY(%(uids)s) OR (id_acceso ~ %(regex)s AND fecha_hora_ingreso >= %(since)s)',
            {"uids": user_ids or ["__none__"], "regex": "^A-[0-9A-F]{12}$", "since": "2026-11-30"},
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
            conn.rollback()
            return

        deleted = {
            "reservation_reason": _delete(conn, "reservation_reason", "reservation_id", reservation_ids),
            "invitation_meta": _delete(conn, "invitation_meta", "invitation_id", visit_ids),
            "HistorialEstadoObjeto": _delete_where(
                conn, "HistorialEstadoObjeto",
                'id_objeto = ANY(%(oids)s) OR id_usuario_reporta = ANY(%(uids)s)',
                {"oids": object_ids or ["__none__"], "uids": user_ids or ["__none__"]},
            ),
            "Incidente": _delete(conn, "Incidente", "id_multa", incident_ids),
            "Prestamo": _delete(conn, "Prestamo", "id_prestamo", loan_ids),
            "ReservaEspacio": _delete(conn, "ReservaEspacio", "id_reserva", reservation_ids),
            "Visita": _delete(conn, "Visita", "id_invitacion", visit_ids),
            "AccesoMiembro": _delete(conn, "AccesoMiembro", "id_acceso", access_ids),
            "HistoricoMembresia": _delete_where(
                conn, "HistoricoMembresia",
                'codigo_usuario = ANY(%(uids)s) OR id_grupo = ANY(%(gids)s)',
                {"uids": user_ids or ["__none__"], "gids": group_ids or ["__none__"]},
            ),
            "Membresia_Grupo": _delete_where(
                conn, "Membresia_Grupo",
                'codigo_usuario = ANY(%(uids)s) OR id_codgrupo = ANY(%(gids)s)',
                {"uids": user_ids or ["__none__"], "gids": group_ids or ["__none__"]},
            ),
            "Elemento": _delete(conn, "Elemento", "id_elemento", object_ids),
            "Espacio": _delete(conn, "Espacio", "id_espacio", space_ids),
            "Externo": _delete(conn, "Externo", "codigo", guest_ids),
            "GrupoTrabajo": _delete(conn, "GrupoTrabajo", "id_grupo", group_ids),
            "Usuario": _delete(conn, "Usuario", "codigo", user_ids),
            "CategoriaObjeto": _delete(conn, "CategoriaObjeto", "id_categoria", category_ids),
        }
        conn.commit()
        print("\nBORRADO")
        for table, count in deleted.items():
            print(f"  {table:24} {count}")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    redis_removed = await _cleanup_redis()
    print(f"  idempotency keys Redis   {redis_removed}")


if __name__ == "__main__":
    asyncio.run(main())
