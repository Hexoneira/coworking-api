from __future__ import annotations

import psycopg

from app.db.connection import execute, fetch_all, fetch_one, fetch_scalar

SQL_GET_USER = 'SELECT * FROM "Usuario" WHERE codigo = %(id)s'
SQL_USER_BY_EMAIL = 'SELECT * FROM "Usuario" WHERE lower(correo) = lower(%(email)s)'
SQL_LIST_USERS = """
    SELECT * FROM "Usuario"
    WHERE (CAST(%(query)s AS text) IS NULL OR lower(nombres) LIKE %(q)s OR lower(apellidos) LIKE %(q)s
           OR lower(correo) LIKE %(q)s OR lower(codigo) LIKE %(q)s)
      AND (CAST(%(role)s AS varchar) IS NULL OR id_rol = %(role)s)
      AND (CAST(%(group_id)s AS varchar) IS NULL OR grupo_trabajo_id_grupo = %(group_id)s)
      AND (CAST(%(active)s AS boolean) IS NULL OR estado_activo = %(active)s)
    ORDER BY lower(nombres), lower(apellidos), codigo
"""
SQL_MIN_HISTORICO_INGRESO = 'SELECT MIN(fecha_ingreso) AS created_at FROM "HistoricoMembresia" WHERE codigo_usuario = %(id)s'
SQL_INSERT_USER = """
    INSERT INTO "Usuario" (codigo, contrasena, nombres, apellidos, correo, totp_secret, estado_activo, id_rol, grupo_trabajo_id_grupo)
    VALUES (%(codigo)s, %(contrasena)s, %(nombres)s, %(apellidos)s, %(correo)s, %(totp_secret)s, %(estado_activo)s, %(id_rol)s, %(grupo_trabajo_id_grupo)s)
    RETURNING *
"""
SQL_UPDATE_USER = """
    UPDATE "Usuario" SET contrasena = %(contrasena)s, nombres = %(nombres)s, apellidos = %(apellidos)s,
        correo = %(correo)s, totp_secret = %(totp_secret)s, estado_activo = %(estado_activo)s,
        id_rol = %(id_rol)s, grupo_trabajo_id_grupo = %(grupo_trabajo_id_grupo)s
    WHERE codigo = %(codigo)s
    RETURNING *
"""


def get_user(conn: psycopg.Connection, user_id: str) -> dict | None:
    return fetch_one(conn, SQL_GET_USER, {"id": user_id})


def get_user_by_email(conn: psycopg.Connection, email: str) -> dict | None:
    return fetch_one(conn, SQL_USER_BY_EMAIL, {"email": email})


def list_users(conn: psycopg.Connection, *, query: str | None, role: str | None, group_id: str | None, active: bool | None) -> list[dict]:
    q = f"%{query.lower()}%" if query else None
    return fetch_all(conn, SQL_LIST_USERS, {"query": query, "q": q, "role": role, "group_id": group_id, "active": active})


def user_created_at(conn: psycopg.Connection, user_id: str):
    return fetch_scalar(conn, SQL_MIN_HISTORICO_INGRESO, {"id": user_id})


def insert_user(conn: psycopg.Connection, row: dict) -> dict:
    return fetch_one(conn, SQL_INSERT_USER, row)


def update_user(conn: psycopg.Connection, row: dict) -> dict:
    return fetch_one(conn, SQL_UPDATE_USER, row)


SQL_LIST_INACTIVE_USERS = """
    SELECT codigo, nombres, apellidos, correo, fecha_creacion
    FROM "Usuario"
    WHERE estado_activo = FALSE
    ORDER BY fecha_creacion DESC
"""
SQL_USERS_WITHOUT_GROUP = """
    SELECT codigo, nombres, apellidos, correo
    FROM "Usuario"
    WHERE grupo_trabajo_id_grupo IS NULL
    ORDER BY codigo
"""
SQL_GROUPS_WITHOUT_MEMBERS = """
    SELECT id_grupo, nombre, fecha_creacion
    FROM "GrupoTrabajo"
    WHERE estado_activo = TRUE
    AND id_grupo NOT IN (SELECT DISTINCT id_grupo FROM Membresia_Grupo WHERE estado = 'activo')
    ORDER BY nombre
"""


def list_inactive_users(conn: psycopg.Connection) -> list[dict]:
    return fetch_all(conn, SQL_LIST_INACTIVE_USERS)


def users_without_group(conn: psycopg.Connection) -> list[dict]:
    return fetch_all(conn, SQL_USERS_WITHOUT_GROUP)


def groups_without_members(conn: psycopg.Connection) -> list[dict]:
    return fetch_all(conn, SQL_GROUPS_WITHOUT_MEMBERS)


class UsersRepository:
    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def get(self, user_id: str) -> dict | None:
        return get_user(self.conn, user_id)

    def by_email(self, email: str) -> dict | None:
        return get_user_by_email(self.conn, email)

    def list(self, *, query: str | None, role: str | None, group_id: str | None, active: bool | None) -> list[dict]:
        return list_users(self.conn, query=query, role=role, group_id=group_id, active=active)

    def save(self, row: dict) -> dict:
        return insert_user(self.conn, row)

    def update(self, row: dict) -> dict:
        return update_user(self.conn, row)

    def delete(self, user_id: str) -> bool:
        return delete_user(self.conn, user_id)

    def count(self) -> int:
        return int(fetch_scalar(self.conn, "SELECT COUNT(*) FROM \"Usuario\"") or 0)


SQL_DELETE_USER = "DELETE FROM \"Usuario\" WHERE codigo = %(id)s"


def delete_user(conn: psycopg.Connection, user_id: str) -> bool:
    return execute(conn, SQL_DELETE_USER, {"id": user_id}) > 0
