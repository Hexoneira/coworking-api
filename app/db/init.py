from sqlalchemy import text

from app.db.session import engine

COMPAT_SQL = [
    'ALTER TABLE "Prestamo" ADD COLUMN IF NOT EXISTS "motivo" TEXT',
    'ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "codigo_acceso" VARCHAR',
    'ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "qr_payload" TEXT',
    'ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "fecha_caducidad" TIMESTAMP',
    'ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "motivo" TEXT',
    'ALTER TABLE "Incidente" ADD COLUMN IF NOT EXISTS "punto_cantidad" INTEGER',
    'ALTER TABLE "Incidente" ADD COLUMN IF NOT EXISTS "objeto_tipo" VARCHAR',
    'ALTER TABLE "Incidente" ADD COLUMN IF NOT EXISTS "objeto_id" VARCHAR',
    """
    INSERT INTO "EstadoMulta" ("id_estado", "codigo", "descripcion")
    VALUES ('EM06', 'ABIERTA', 'Abierta')
    ON CONFLICT ("id_estado") DO NOTHING
    """,
    """
    INSERT INTO "Rol" ("id_rol", "nombre", "descripcion")
    VALUES ('MEMB', 'Miembro', 'Usuario miembro del coworking')
    ON CONFLICT ("id_rol") DO NOTHING
    """,
]


def ensure_compat():
    with engine.begin() as conn:
        for stmt in COMPAT_SQL:
            conn.execute(text(stmt))
