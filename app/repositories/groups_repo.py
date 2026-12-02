from __future__ import annotations

import psycopg

from app.db.connection import fetch_all, fetch_one

SQL_GET_GROUP = 'SELECT * FROM "GrupoTrabajo" WHERE id_grupo = %(id)s'
SQL_GROUP_BY_NAME = 'SELECT * FROM "GrupoTrabajo" WHERE nombre = %(name)s'
SQL_LIST_GROUPS = 'SELECT * FROM "GrupoTrabajo" ORDER BY id_grupo'
SQL_LIST_GROUPS_ACTIVE = 'SELECT * FROM "GrupoTrabajo" WHERE estado_activo = TRUE ORDER BY id_grupo'
SQL_INSERT_GROUP = """
    INSERT INTO "GrupoTrabajo" (id_grupo, nombre, descripcion, fecha_creacion, estado_activo)
    VALUES (%(id_grupo)s, %(nombre)s, %(descripcion)s, %(fecha_creacion)s, %(estado_activo)s)
    RETURNING *
"""
SQL_UPDATE_GROUP = """
    UPDATE "GrupoTrabajo" SET nombre = %(nombre)s, descripcion = %(descripcion)s, estado_activo = %(estado_activo)s
    WHERE id_grupo = %(id_grupo)s
    RETURNING *
"""
SQL_ADMIN_COUNT = """
    SELECT COUNT(*) AS n FROM "Membresia_Grupo" m
    JOIN "Usuario" u ON u.codigo = m.codigo_usuario
    WHERE m.id_codgrupo = %(group_id)s AND m.estado = 'activo' AND u.id_rol = 'R04'
"""
SQL_ACTIVE_MEMBERSHIPS_WITH_USERS = """
    SELECT m.id_codgrupo, m.codigo_usuario, m.estado, m.periodo, u.codigo, u.nombres, u.apellidos, u.id_rol, u.grupo_trabajo_id_grupo
    FROM "Membresia_Grupo" m JOIN "Usuario" u ON u.codigo = m.codigo_usuario
    WHERE m.id_codgrupo = %(group_id)s AND m.estado = 'activo'
"""
SQL_MEMBERSHIP = 'SELECT * FROM "Membresia_Grupo" WHERE id_codgrupo = %(group_id)s AND codigo_usuario = %(user_id)s'
SQL_ACTIVE_MEMBERSHIPS_OF_USER = 'SELECT * FROM "Membresia_Grupo" WHERE codigo_usuario = %(user_id)s AND estado = \'activo\''
SQL_LIST_MEMBERSHIPS = """
    SELECT m.id_codgrupo, m.codigo_usuario, m.estado, m.periodo,
           u.codigo AS u_codigo, u.nombres AS u_nombres, u.apellidos AS u_apellidos,
           u.id_rol AS u_id_rol, u.grupo_trabajo_id_grupo AS u_grupo
    FROM "Membresia_Grupo" m JOIN "Usuario" u ON u.codigo = m.codigo_usuario
    WHERE m.id_codgrupo = %(group_id)s
      AND (CAST(%(status)s AS varchar) IS NULL OR m.estado = %(status)s)
"""
SQL_FIRST_HISTORICO = """
    SELECT * FROM "HistoricoMembresia"
    WHERE id_grupo = %(group_id)s AND codigo_usuario = %(user_id)s
    ORDER BY fecha_ingreso
    LIMIT 1
"""
SQL_HISTORICO_OF = """
    SELECT * FROM "HistoricoMembresia"
    WHERE id_grupo = %(group_id)s AND codigo_usuario = %(user_id)s
    ORDER BY fecha_ingreso
"""
SQL_HISTORICO_ALL_OF_GROUP = 'SELECT * FROM "HistoricoMembresia" WHERE id_grupo = %(group_id)s'
SQL_INSERT_MEMBERSHIP = """
    INSERT INTO "Membresia_Grupo" (id_codgrupo, codigo_usuario, estado, periodo)
    VALUES (%(id_codgrupo)s, %(codigo_usuario)s, %(estado)s, %(periodo)s)
    ON CONFLICT (id_codgrupo, codigo_usuario) DO UPDATE SET estado = EXCLUDED.estado, periodo = EXCLUDED.periodo
    RETURNING *
"""
SQL_UPDATE_MEMBERSHIP = """
    UPDATE "Membresia_Grupo" SET estado = %(estado)s, periodo = %(periodo)s
    WHERE id_codgrupo = %(id_codgrupo)s AND codigo_usuario = %(codigo_usuario)s
    RETURNING *
"""
SQL_INSERT_HISTORICO = """
    INSERT INTO "HistoricoMembresia" (id_historico, codigo_usuario, id_grupo, id_rol, fecha_ingreso, fecha_fin, estado)
    VALUES (%(id_historico)s, %(codigo_usuario)s, %(id_grupo)s, %(id_rol)s, %(fecha_ingreso)s, %(fecha_fin)s, %(estado)s)
    RETURNING *
"""


def get_group(conn, group_id):
    return fetch_one(conn, SQL_GET_GROUP, {"id": group_id})


def get_group_by_name(conn, name):
    return fetch_one(conn, SQL_GROUP_BY_NAME, {"name": name})


def list_groups(conn, include_inactive=False):
    return fetch_all(conn, SQL_LIST_GROUPS if include_inactive else SQL_LIST_GROUPS_ACTIVE)


def insert_group(conn, row):
    return fetch_one(conn, SQL_INSERT_GROUP, row)


def update_group(conn, row):
    return fetch_one(conn, SQL_UPDATE_GROUP, row)


def admin_count(conn, group_id) -> int:
    from app.db.connection import fetch_scalar
    return int(fetch_scalar(conn, SQL_ADMIN_COUNT, {"group_id": group_id}) or 0)


def active_memberships_with_users(conn, group_id):
    return fetch_all(conn, SQL_ACTIVE_MEMBERSHIPS_WITH_USERS, {"group_id": group_id})


def get_membership(conn, group_id, user_id):
    return fetch_one(conn, SQL_MEMBERSHIP, {"group_id": group_id, "user_id": user_id})


def active_memberships_of_user(conn, user_id):
    return fetch_all(conn, SQL_ACTIVE_MEMBERSHIPS_OF_USER, {"user_id": user_id})


def list_memberships(conn, group_id, status=None):
    return fetch_all(conn, SQL_LIST_MEMBERSHIPS, {"group_id": group_id, "status": status.lower() if status else None})


def first_historico(conn, group_id, user_id):
    return fetch_one(conn, SQL_FIRST_HISTORICO, {"group_id": group_id, "user_id": user_id})


def historico_of(conn, group_id, user_id):
    return fetch_all(conn, SQL_HISTORICO_OF, {"group_id": group_id, "user_id": user_id})


def historico_all_of_group(conn, group_id):
    return fetch_all(conn, SQL_HISTORICO_ALL_OF_GROUP, {"group_id": group_id})


def upsert_membership(conn, row):
    return fetch_one(conn, SQL_INSERT_MEMBERSHIP, row)


def update_membership(conn, row):
    return fetch_one(conn, SQL_UPDATE_MEMBERSHIP, row)


def insert_historico(conn, row):
    return fetch_one(conn, SQL_INSERT_HISTORICO, row)
