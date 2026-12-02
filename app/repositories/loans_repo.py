from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one, fetch_scalar

SQL_LOANS_JOIN = """
    SELECT p.*, e.nombre AS elemento_nombre, e.id_grupo_trabajo AS elemento_grupo,
           u.grupo_trabajo_id_grupo AS solicitante_grupo
    FROM "Prestamo" p
    LEFT JOIN "Elemento" e ON e.id_elemento = p.id_elemento
    LEFT JOIN "Usuario" u ON u.codigo = p.id_usuario_solicitante
"""
SQL_GET_LOAN = SQL_LOANS_JOIN + ' WHERE p.id_prestamo = %(id)s'
SQL_LIST_LOANS = SQL_LOANS_JOIN + """
    WHERE (CAST(%(borrower_id)s AS varchar) IS NULL OR p.id_usuario_solicitante = %(borrower_id)s)
      AND (CAST(%(owner_group_id)s AS varchar) IS NULL OR e.id_grupo_trabajo = %(owner_group_id)s)
      AND (CAST(%(status_id)s AS varchar) IS NULL OR p.id_estado_prestamo = %(status_id)s)
      AND (CAST(%(open)s AS boolean) = FALSE OR (p.id_estado_prestamo = 'EP02' AND p.devolucion_real IS NULL))
    ORDER BY p.fecha_prestamo DESC
"""
SQL_INSERT_LOAN = """
    INSERT INTO "Prestamo" (id_prestamo, fecha_prestamo, devolucion_esperada, devolucion_real, id_usuario_solicitante, id_elemento, id_estado_prestamo)
    VALUES (%(id_prestamo)s, %(fecha_prestamo)s, %(devolucion_esperada)s, %(devolucion_real)s, %(id_usuario_solicitante)s, %(id_elemento)s, %(id_estado_prestamo)s)
"""
SQL_UPDATE_LOAN = """
    UPDATE "Prestamo" SET devolucion_esperada = %(devolucion_esperada)s, devolucion_real = %(devolucion_real)s,
        id_estado_prestamo = %(id_estado_prestamo)s
    WHERE id_prestamo = %(id_prestamo)s
"""
SQL_COUNT_OPEN_LOANS_OF_USER = """
    SELECT COUNT(*) FROM "Prestamo"
    WHERE id_usuario_solicitante = %(user_id)s AND id_estado_prestamo = 'EP02' AND devolucion_real IS NULL
"""
SQL_OPEN_LOAN_OF_OBJECT = """
    SELECT id_prestamo FROM "Prestamo"
    WHERE id_elemento = %(object_id)s AND id_estado_prestamo = 'EP02' AND devolucion_real IS NULL
    LIMIT 1
"""


def get_loan(conn, loan_id):
    return fetch_one(conn, SQL_GET_LOAN, {"id": loan_id})


def list_loans(conn, borrower_user_id=None, owner_group_id=None, status_id=None, open=False):
    return fetch_all(conn, SQL_LIST_LOANS, {
        "borrower_id": borrower_user_id,
        "owner_group_id": owner_group_id,
        "status_id": status_id,
        "open": open,
    })


def insert_loan(conn, row):
    execute(conn, SQL_INSERT_LOAN, row)
    return get_loan(conn, row["id_prestamo"])


def update_loan(conn, row):
    execute(conn, SQL_UPDATE_LOAN, row)
    return get_loan(conn, row["id_prestamo"])


def count_open_loans_of_user(conn, user_id) -> int:
    return int(fetch_scalar(conn, SQL_COUNT_OPEN_LOANS_OF_USER, {"user_id": user_id}) or 0)


def open_loan_of_object(conn, object_id):
    return fetch_one(conn, SQL_OPEN_LOAN_OF_OBJECT, {"object_id": object_id})
