from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_GET_VISITA = 'SELECT * FROM "Visita" WHERE id_invitacion = %(id)s'
SQL_LIST_VISITAS = """
    SELECT * FROM "Visita"
    WHERE (CAST(%(host_id)s AS varchar) IS NULL OR id_usuario_anfitrion = %(host_id)s)
    ORDER BY fecha_creacion DESC
"""
SQL_INSERT_VISITA = """
    INSERT INTO "Visita" (id_invitacion, fecha_creacion, fecha_hora_ingreso, fecha_hora_salida, estado, id_usuario_anfitrion, id_externo, id_espacio)
    VALUES (%(id_invitacion)s, %(fecha_creacion)s, %(fecha_hora_ingreso)s, %(fecha_hora_salida)s, %(estado)s, %(id_usuario_anfitrion)s, %(id_externo)s, %(id_espacio)s)
"""
SQL_UPDATE_VISITA = """
    UPDATE "Visita" SET fecha_hora_ingreso = %(fecha_hora_ingreso)s, fecha_hora_salida = %(fecha_hora_salida)s, estado = %(estado)s
    WHERE id_invitacion = %(id_invitacion)s
"""
SQL_GET_EXTERNO = 'SELECT * FROM "Externo" WHERE codigo = %(id)s'
SQL_UPSERT_EXTERNO = """
    INSERT INTO "Externo" (codigo, nombres, apellidos, correo, telefono)
    VALUES (%(codigo)s, %(nombres)s, %(apellidos)s, %(correo)s, %(telefono)s)
    ON CONFLICT (codigo) DO UPDATE SET nombres = EXCLUDED.nombres, apellidos = EXCLUDED.apellidos,
        correo = EXCLUDED.correo, telefono = EXCLUDED.telefono
    RETURNING *
"""
SQL_GET_META = 'SELECT purpose, valid_until FROM invitation_meta WHERE invitation_id = %(id)s'
SQL_UPSERT_META = """
    INSERT INTO invitation_meta (invitation_id, purpose, valid_until, created_at)
    VALUES (%(id)s, %(purpose)s, %(valid_until)s, NOW())
    ON CONFLICT (invitation_id) DO UPDATE SET
        purpose = COALESCE(EXCLUDED.purpose, invitation_meta.purpose),
        valid_until = COALESCE(EXCLUDED.valid_until, invitation_meta.valid_until)
"""
SQL_ACTIVE_SANCTION_OF_USER = """
    SELECT 1 FROM "Incidente" i
    WHERE i.id_usuario = %(uid)s AND i.id_estado_multa = 'EM01'
      AND (i.fin_sancion IS NULL OR i.fin_sancion > NOW())
    LIMIT 1
"""
SQL_OPEN_INVITATION_OF_HOST = """
    SELECT 1 FROM "Visita" WHERE id_usuario_anfitrion = %(h)s AND estado IN ('Pendiente','En curso') LIMIT 1
"""


def get_visita(conn, invitation_id):
    return fetch_one(conn, SQL_GET_VISITA, {"id": invitation_id})


def list_visitas(conn, host_id=None):
    return fetch_all(conn, SQL_LIST_VISITAS, {"host_id": host_id})


def insert_visita(conn, row):
    execute(conn, SQL_INSERT_VISITA, row)
    return get_visita(conn, row["id_invitacion"])


def update_visita(conn, row):
    execute(conn, SQL_UPDATE_VISITA, row)
    return get_visita(conn, row["id_invitacion"])


def get_externo(conn, codigo):
    return fetch_one(conn, SQL_GET_EXTERNO, {"id": codigo})


def upsert_externo(conn, row):
    return fetch_one(conn, SQL_UPSERT_EXTERNO, row)


def get_meta(conn, invitation_id):
    return fetch_one(conn, SQL_GET_META, {"id": invitation_id}) or {}


def upsert_meta(conn, invitation_id, purpose, valid_until):
    execute(conn, SQL_UPSERT_META, {"id": invitation_id, "purpose": purpose, "valid_until": valid_until})


def has_active_sanction(conn, user_id) -> bool:
    return fetch_one(conn, SQL_ACTIVE_SANCTION_OF_USER, {"uid": user_id}) is not None


def open_invitation_of_host(conn, host_id):
    return fetch_one(conn, SQL_OPEN_INVITATION_OF_HOST, {"h": host_id})
