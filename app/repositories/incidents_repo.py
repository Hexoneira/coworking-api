from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_INCIDENTS_JOIN = """
    SELECT i.*, tf.codigo AS tipo_codigo
    FROM "Incidente" i
    LEFT JOIN "TipoFalta" tf ON tf.id_tipo_falta = i.id_tipo_falta
"""
SQL_GET_INCIDENT = SQL_INCIDENTS_JOIN + ' WHERE i.id_multa = %(id)s'
SQL_LIST_INCIDENTS = SQL_INCIDENTS_JOIN + """
    WHERE (CAST(%(subject_user_id)s AS varchar) IS NULL OR i.id_usuario = %(subject_user_id)s)
    ORDER BY i.fecha_falta DESC
"""
SQL_INSERT_INCIDENT = """
    INSERT INTO "Incidente" (id_multa, id_tipo_falta, descripcion, fecha_falta, fin_sancion, id_usuario, id_estado_multa,
        id_prestamo_relacionado, id_visita_relacionada, id_elemento_involucrado, id_espacio_involucrado)
    VALUES (%(id_multa)s, %(id_tipo_falta)s, %(descripcion)s, %(fecha_falta)s, %(fin_sancion)s, %(id_usuario)s, %(id_estado_multa)s,
        %(id_prestamo_relacionado)s, %(id_visita_relacionada)s, %(id_elemento_involucrado)s, %(id_espacio_involucrado)s)
"""
SQL_UPDATE_INCIDENT_STATE = """
    UPDATE "Incidente" SET id_estado_multa = %(estado)s, fin_sancion = %(fin_sancion)s
    WHERE id_multa = %(id)s
"""
SQL_GET_TIPO_FALTA = 'SELECT * FROM "TipoFalta" WHERE id_tipo_falta = %(id)s'


def get_incident(conn, incident_id):
    return fetch_one(conn, SQL_GET_INCIDENT, {"id": incident_id})


def list_incidents(conn, subject_user_id=None):
    return fetch_all(conn, SQL_LIST_INCIDENTS, {"subject_user_id": subject_user_id})


def insert_incident(conn, row):
    execute(conn, SQL_INSERT_INCIDENT, row)
    return get_incident(conn, row["id_multa"])


def update_incident_state(conn, incident_id, estado, fin_sancion):
    execute(conn, SQL_UPDATE_INCIDENT_STATE, {"id": incident_id, "estado": estado, "fin_sancion": fin_sancion})
    return get_incident(conn, incident_id)


def get_tipo_falta(conn, tipo_id):
    return fetch_one(conn, SQL_GET_TIPO_FALTA, {"id": tipo_id})
