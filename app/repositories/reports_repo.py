from __future__ import annotations

from app.db.connection import fetch_all, fetch_scalar

SQL_GUEST_ENTRIES = """
    SELECT id_externo, fecha_hora_ingreso
    FROM "Visita"
    WHERE id_usuario_anfitrion = %(host_id)s
      AND fecha_hora_ingreso IS NOT NULL
      AND fecha_hora_ingreso >= %(from_dt)s
      AND fecha_hora_ingreso <= %(to_dt)s
"""
SQL_BLOCKING_RESERVATIONS_OF_SPACE = """
    SELECT id_reserva, fecha_hora_inicio, fecha_hora_fin
    FROM "ReservaEspacio"
    WHERE id_espacio = %(space_id)s
      AND id_estado_reserva IN ('ER01', 'ER03', 'ER04')
      AND fecha_hora_inicio < %(to_dt)s
      AND fecha_hora_fin > %(from_dt)s
    ORDER BY fecha_hora_inicio
"""
SQL_PRESENCE_MEMBERS = """
    SELECT a.codigo_usuario, a.fecha_hora_ingreso, a.fecha_hora_salida, u.nombres, u.apellidos
    FROM "AccesoMiembro" a
    LEFT JOIN "Usuario" u ON u.codigo = a.codigo_usuario
    WHERE a.fecha_hora_ingreso IS NOT NULL
      AND a.fecha_hora_ingreso < %(to_dt)s
      AND (a.fecha_hora_salida IS NULL OR a.fecha_hora_salida > %(from_dt)s)
"""
SQL_PRESENCE_GUESTS = """
    SELECT v.id_invitacion, v.id_externo, v.id_usuario_anfitrion, v.fecha_hora_ingreso, v.fecha_hora_salida,
           e.nombres, e.apellidos
    FROM "Visita" v
    LEFT JOIN "Externo" e ON e.codigo = v.id_externo
    WHERE v.fecha_hora_ingreso IS NOT NULL
      AND v.fecha_hora_ingreso < %(to_dt)s
      AND (v.fecha_hora_salida IS NULL OR v.fecha_hora_salida > %(from_dt)s)
"""
SQL_GROUP_INVENTORY_TOTAL = 'SELECT COUNT(*) FROM "Elemento" WHERE id_grupo_trabajo = %(g)s'
SQL_GROUP_EXTERNAL_LOANED = """
    SELECT COUNT(DISTINCT p.id_elemento)
    FROM "Prestamo" p
    JOIN "Elemento" e ON e.id_elemento = p.id_elemento
    JOIN "Usuario" u ON u.codigo = p.id_usuario_solicitante
    WHERE e.id_grupo_trabajo = %(g)s
      AND p.id_estado_prestamo = 'EP02'
      AND p.devolucion_real IS NULL
      AND u.grupo_trabajo_id_grupo <> %(g)s
"""


def guest_entries(conn, host_id, from_dt, to_dt):
    return fetch_all(conn, SQL_GUEST_ENTRIES, {"host_id": host_id, "from_dt": from_dt, "to_dt": to_dt})


def blocking_reservations_of_space(conn, space_id, from_dt, to_dt):
    return fetch_all(conn, SQL_BLOCKING_RESERVATIONS_OF_SPACE, {"space_id": space_id, "from_dt": from_dt, "to_dt": to_dt})


def presence_members(conn, from_dt, to_dt):
    return fetch_all(conn, SQL_PRESENCE_MEMBERS, {"from_dt": from_dt, "to_dt": to_dt})


def presence_guests(conn, from_dt, to_dt):
    return fetch_all(conn, SQL_PRESENCE_GUESTS, {"from_dt": from_dt, "to_dt": to_dt})


def group_inventory_total(conn, group_id) -> int:
    return int(fetch_scalar(conn, SQL_GROUP_INVENTORY_TOTAL, {"g": group_id}) or 0)


def group_external_loaned(conn, group_id) -> int:
    return int(fetch_scalar(conn, SQL_GROUP_EXTERNAL_LOANED, {"g": group_id}) or 0)
