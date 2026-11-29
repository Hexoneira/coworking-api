"""v1 support tables

Revision ID: 001_v1_support
Revises: 
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa

revision = "001_v1_support"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE IF NOT EXISTS audit_log (
        id VARCHAR PRIMARY KEY,
        request_id VARCHAR,
        actor_user_id VARCHAR,
        action VARCHAR NOT NULL,
        resource_type VARCHAR NOT NULL,
        resource_id VARCHAR,
        status_code INTEGER,
        metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS user_security_state (
        user_id VARCHAR PRIMARY KEY,
        password_change_required BOOLEAN NOT NULL DEFAULT FALSE,
        updated_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS reservation_reason (
        reservation_id VARCHAR PRIMARY KEY,
        reason TEXT NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS invitation_meta (
        invitation_id VARCHAR PRIMARY KEY,
        purpose TEXT,
        valid_until TIMESTAMP,
        created_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
    """)

    # R06 reception role catalog - idempotent data insert only
    op.execute("""
    INSERT INTO "Rol" ("id_rol", "nombre", "descripcion")
    SELECT 'R06', 'Recepción', 'Accesos, pases y ocupación'
    WHERE NOT EXISTS (SELECT 1 FROM "Rol" WHERE "id_rol" = 'R06');
    """)


def downgrade() -> None:
    op.execute("""
    DELETE FROM "Rol" WHERE "id_rol" = 'R06' AND NOT EXISTS (SELECT 1 FROM "Usuario" WHERE "id_rol" = 'R06');
    DROP TABLE IF EXISTS invitation_meta;
    DROP TABLE IF EXISTS reservation_reason;
    DROP TABLE IF EXISTS user_security_state;
    DROP TABLE IF EXISTS audit_log;
    """)
