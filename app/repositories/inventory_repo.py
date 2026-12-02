from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_LIST_CATEGORIES = 'SELECT * FROM "CategoriaObjeto" ORDER BY id_categoria'
SQL_GET_CATEGORY = 'SELECT * FROM "CategoriaObjeto" WHERE id_categoria = %(id)s'
SQL_INSERT_CATEGORY = 'INSERT INTO "CategoriaObjeto" (id_categoria, nombre, descripcion) VALUES (%(id_categoria)s, %(nombre)s, %(descripcion)s)'
SQL_UPDATE_CATEGORY = 'UPDATE "CategoriaObjeto" SET nombre = %(nombre)s, descripcion = %(descripcion)s WHERE id_categoria = %(id_categoria)s'
SQL_LIST_OBJECTS = """
    SELECT * FROM "Elemento"
    WHERE (CAST(%(category_id)s AS varchar) IS NULL OR id_categoria = %(category_id)s)
      AND (CAST(%(owner_group_id)s AS varchar) IS NULL OR id_grupo_trabajo = %(owner_group_id)s)
    ORDER BY id_elemento
"""
SQL_GET_OBJECT = 'SELECT * FROM "Elemento" WHERE id_elemento = %(id)s'
SQL_INSERT_OBJECT = """
    INSERT INTO "Elemento" (id_elemento, nombre, nro_serie, permite_prestamo_externo, valor_estimado, id_categoria, id_grupo_trabajo, id_estado_elemento)
    VALUES (%(id_elemento)s, %(nombre)s, %(nro_serie)s, %(permite_prestamo_externo)s, %(valor_estimado)s, %(id_categoria)s, %(id_grupo_trabajo)s, %(id_estado_elemento)s)
"""
SQL_UPDATE_OBJECT = """
    UPDATE "Elemento" SET nombre = %(nombre)s, nro_serie = %(nro_serie)s, permite_prestamo_externo = %(permite_prestamo_externo)s,
        valor_estimado = %(valor_estimado)s, id_categoria = %(id_categoria)s, id_grupo_trabajo = %(id_grupo_trabajo)s, id_estado_elemento = %(id_estado_elemento)s
    WHERE id_elemento = %(id_elemento)s
"""
SQL_INSERT_HISTORY = """
    INSERT INTO "HistorialEstadoObjeto" (id_historial, id_objeto, fecha_cambio, estado_anterior, nuevo_estado, observaciones, id_usuario_reporta)
    VALUES (%(id_historial)s, %(id_objeto)s, %(fecha_cambio)s, %(estado_anterior)s, %(nuevo_estado)s, %(observaciones)s, %(id_usuario_reporta)s)
"""
SQL_OBJECT_HISTORY = 'SELECT * FROM "HistorialEstadoObjeto" WHERE id_objeto = %(object_id)s ORDER BY fecha_cambio DESC'


def list_categories(conn):
    return fetch_all(conn, SQL_LIST_CATEGORIES)


def get_category(conn, category_id):
    return fetch_one(conn, SQL_GET_CATEGORY, {"id": category_id})


def insert_category(conn, row):
    execute(conn, SQL_INSERT_CATEGORY, row)
    return get_category(conn, row["id_categoria"])


def update_category(conn, row):
    execute(conn, SQL_UPDATE_CATEGORY, row)
    return get_category(conn, row["id_categoria"])


def list_objects(conn, category_id=None, owner_group_id=None):
    return fetch_all(conn, SQL_LIST_OBJECTS, {"category_id": category_id, "owner_group_id": owner_group_id})


def get_object(conn, object_id):
    return fetch_one(conn, SQL_GET_OBJECT, {"id": object_id})


def insert_object(conn, row):
    execute(conn, SQL_INSERT_OBJECT, row)
    return get_object(conn, row["id_elemento"])


def update_object(conn, row):
    execute(conn, SQL_UPDATE_OBJECT, row)
    return get_object(conn, row["id_elemento"])


def insert_history(conn, row):
    execute(conn, SQL_INSERT_HISTORY, row)


def object_history(conn, object_id):
    return fetch_all(conn, SQL_OBJECT_HISTORY, {"object_id": object_id})
