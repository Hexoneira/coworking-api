from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_SPACES_JOIN = """
    SELECT e.*, t.codigo AS tipo_codigo, es.codigo AS estado_codigo
    FROM "Espacio" e
    LEFT JOIN "TipoEspacio" t ON t.id_tipo_espacio = e.id_tipo_espacio
    LEFT JOIN "EstadoEspacio" es ON es.id_estado = e.id_estado_espacio
"""
SQL_SPACE_BY_ID = SQL_SPACES_JOIN + ' WHERE e.id_espacio = %(id)s'
SQL_SPACE_BY_ID_OPTIONAL = SQL_SPACES_JOIN + ' WHERE (CAST(%(id)s AS varchar) IS NULL OR e.id_espacio = %(id)s)'
SQL_INSERT_SPACE = """
    INSERT INTO "Espacio" (id_espacio, nombre, capacidad_maxima, modalidad_uso, id_tipo_espacio, id_direccion, id_estado_espacio)
    VALUES (%(id_espacio)s, %(nombre)s, %(capacidad_maxima)s, %(modalidad_uso)s, %(id_tipo_espacio)s, %(id_direccion)s, %(id_estado_espacio)s)
"""
SQL_UPDATE_SPACE = """
    UPDATE "Espacio" SET nombre = %(nombre)s, capacidad_maxima = %(capacidad_maxima)s, modalidad_uso = %(modalidad_uso)s,
        id_tipo_espacio = %(id_tipo_espacio)s, id_direccion = %(id_direccion)s, id_estado_espacio = %(id_estado_espacio)s
    WHERE id_espacio = %(id_espacio)s
"""
SQL_RESERVATIONS_OF_SPACE = 'SELECT * FROM "ReservaEspacio" WHERE id_espacio = %(space_id)s'


def list_spaces(conn):
    return fetch_all(conn, SQL_SPACES_JOIN)


def list_spaces_optional_id(conn, space_id):
    return fetch_all(conn, SQL_SPACE_BY_ID_OPTIONAL, {"id": space_id})


def get_space(conn, space_id):
    return fetch_one(conn, SQL_SPACE_BY_ID, {"id": space_id})


def insert_space(conn, row):
    execute(conn, SQL_INSERT_SPACE, row)
    return get_space(conn, row["id_espacio"])


def update_space(conn, row):
    execute(conn, SQL_UPDATE_SPACE, row)
    return get_space(conn, row["id_espacio"])


def reservations_of_space(conn, space_id):
    return fetch_all(conn, SQL_RESERVATIONS_OF_SPACE, {"space_id": space_id})
