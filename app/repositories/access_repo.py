from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_OPEN_ACCESS_OF_MEMBER = 'SELECT * FROM "AccesoMiembro" WHERE codigo_usuario = %(uid)s AND fecha_hora_salida IS NULL'
SQL_LIST_OPEN_ACCESS = """
    SELECT a.*, u.nombres, u.apellidos, u.grupo_trabajo_id_grupo
    FROM "AccesoMiembro" a LEFT JOIN "Usuario" u ON u.codigo = a.codigo_usuario
    WHERE a.fecha_hora_salida IS NULL
"""
SQL_LIST_ACCESS = """
    SELECT a.*, u.nombres, u.apellidos
    FROM "AccesoMiembro" a LEFT JOIN "Usuario" u ON u.codigo = a.codigo_usuario
    WHERE (CAST(%(subject_id)s AS varchar) IS NULL OR a.codigo_usuario = %(subject_id)s)
"""
SQL_INSERT_ACCESS = """
    INSERT INTO "AccesoMiembro" (id_acceso, codigo_usuario, fecha_hora_ingreso, fecha_hora_salida, estado)
    VALUES (%(id_acceso)s, %(codigo_usuario)s, %(fecha_hora_ingreso)s, %(fecha_hora_salida)s, %(estado)s)
"""
SQL_CLOSE_ACCESS = """
    UPDATE "AccesoMiembro" SET fecha_hora_salida = %(salida)s, estado = %(estado)s
    WHERE id_acceso = %(id)s
"""
SQL_VISITAS_IN_PROGRESS = """
    SELECT v.*, e.nombres AS ex_nombres, e.apellidos AS ex_apellidos,
           u.nombres AS host_nombres, u.apellidos AS host_apellidos, u.grupo_trabajo_id_grupo AS host_grupo
    FROM "Visita" v
    LEFT JOIN "Externo" e ON e.codigo = v.id_externo
    LEFT JOIN "Usuario" u ON u.codigo = v.id_usuario_anfitrion
    WHERE v.estado = 'En curso' AND v.fecha_hora_salida IS NULL
"""
SQL_VISITAS_WITH_NAMES = """
    SELECT v.*, e.nombres AS ex_nombres, e.apellidos AS ex_apellidos,
           u.nombres AS host_nombres, u.apellidos AS host_apellidos, u.grupo_trabajo_id_grupo AS host_grupo
    FROM "Visita" v
    LEFT JOIN "Externo" e ON e.codigo = v.id_externo
    LEFT JOIN "Usuario" u ON u.codigo = v.id_usuario_anfitrion
    WHERE (CAST(%(subject_id)s AS varchar) IS NULL OR v.id_invitacion = %(subject_id)s)
"""
SQL_NOAUT_ACTIVE_OF_USER = """
    SELECT 1 FROM "Incidente" i
    JOIN "TipoFalta" tf ON tf.id_tipo_falta = i.id_tipo_falta
    WHERE i.id_usuario = %(u)s AND i.id_estado_multa = 'EM01'
      AND (i.fin_sancion IS NULL OR i.fin_sancion > NOW()) AND tf.codigo = 'NOAUT'
    LIMIT 1
"""
SQL_ANY_ACTIVE_SANCTION_OF_USER = """
    SELECT 1 FROM "Incidente"
    WHERE id_usuario = %(u)s AND id_estado_multa = 'EM01' AND (fin_sancion IS NULL OR fin_sancion > NOW())
    LIMIT 1
"""


def open_access_of_member(conn, user_id):
    return fetch_one(conn, SQL_OPEN_ACCESS_OF_MEMBER, {"uid": user_id})


def list_open_access(conn):
    return fetch_all(conn, SQL_LIST_OPEN_ACCESS)


def list_access(conn, subject_id=None):
    return fetch_all(conn, SQL_LIST_ACCESS, {"subject_id": subject_id})


def insert_access(conn, row):
    execute(conn, SQL_INSERT_ACCESS, row)
    return row


def close_access(conn, access_id, salida):
    execute(conn, SQL_CLOSE_ACCESS, {"id": access_id, "salida": salida, "estado": 'Cerrado'})


def visitas_in_progress(conn):
    return fetch_all(conn, SQL_VISITAS_IN_PROGRESS)


def visitas_with_names(conn, subject_id=None):
    return fetch_all(conn, SQL_VISITAS_WITH_NAMES, {"subject_id": subject_id})


def noaut_active_of_user(conn, user_id):
    return fetch_one(conn, SQL_NOAUT_ACTIVE_OF_USER, {"u": user_id})


def any_active_sanction_of_user(conn, user_id):
    return fetch_one(conn, SQL_ANY_ACTIVE_SANCTION_OF_USER, {"u": user_id})
