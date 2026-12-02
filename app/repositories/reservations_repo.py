from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_LIST_RESERVATIONS = """
    SELECT * FROM "ReservaEspacio"
    WHERE (CAST(%(requester_id)s AS varchar) IS NULL OR id_usuario = %(requester_id)s)
      AND (CAST(%(space_id)s AS varchar) IS NULL OR id_espacio = %(space_id)s)
    ORDER BY fecha_hora_inicio DESC
"""
SQL_GET_RESERVATION = 'SELECT * FROM "ReservaEspacio" WHERE id_reserva = %(id)s'
SQL_INSERT_RESERVATION = """
    INSERT INTO "ReservaEspacio" (id_reserva, fecha_hora_inicio, fecha_hora_fin, id_usuario, id_espacio, id_estado_reserva)
    VALUES (%(id_reserva)s, %(fecha_hora_inicio)s, %(fecha_hora_fin)s, %(id_usuario)s, %(id_espacio)s, %(id_estado_reserva)s)
"""
SQL_UPDATE_RESERVATION_STATUS = 'UPDATE "ReservaEspacio" SET id_estado_reserva = %(estado)s WHERE id_reserva = %(id)s'
SQL_OVERLAPPING_RESERVATION = """
    SELECT id_reserva FROM "ReservaEspacio"
    WHERE id_espacio = %(space_id)s AND id_estado_reserva IN ('ER01','ER03','ER04')
      AND fecha_hora_inicio < %(ends_at)s AND fecha_hora_fin > %(starts_at)s
    LIMIT 1
"""
SQL_GET_REASON = 'SELECT reason, created_at FROM reservation_reason WHERE reservation_id = %(id)s'
SQL_UPSERT_REASON = """
    INSERT INTO reservation_reason (reservation_id, reason, created_at)
    VALUES (%(id)s, %(reason)s, NOW())
    ON CONFLICT (reservation_id) DO UPDATE SET reason = EXCLUDED.reason
"""


def list_reservations(conn, requester_id=None, space_id=None):
    return fetch_all(conn, SQL_LIST_RESERVATIONS, {"requester_id": requester_id, "space_id": space_id})


def get_reservation(conn, reservation_id):
    return fetch_one(conn, SQL_GET_RESERVATION, {"id": reservation_id})


def insert_reservation(conn, row):
    execute(conn, SQL_INSERT_RESERVATION, row)
    return get_reservation(conn, row["id_reserva"])


def update_reservation_status(conn, reservation_id, estado):
    execute(conn, SQL_UPDATE_RESERVATION_STATUS, {"estado": estado, "id": reservation_id})
    return get_reservation(conn, reservation_id)


def overlapping_reservation(conn, space_id, starts_at, ends_at):
    return fetch_one(conn, SQL_OVERLAPPING_RESERVATION, {"space_id": space_id, "starts_at": starts_at, "ends_at": ends_at})


def get_reason(conn, reservation_id):
    return fetch_one(conn, SQL_GET_REASON, {"id": reservation_id})


def upsert_reason(conn, reservation_id, reason):
    execute(conn, SQL_UPSERT_REASON, {"id": reservation_id, "reason": reason})
