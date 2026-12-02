from __future__ import annotations

from app.db.connection import execute

SQL_INSERT_AUDIT_LOG = """
    INSERT INTO audit_log (id, request_id, actor_user_id, action, resource_type, resource_id, status_code, metadata, created_at)
    VALUES (%(id)s, %(request_id)s, %(actor_user_id)s, %(action)s, %(resource_type)s, %(resource_id)s, %(status_code)s, CAST(%(metadata)s AS JSONB), %(created_at)s)
"""


def insert_audit_log(conn, row: dict) -> None:
    execute(conn, SQL_INSERT_AUDIT_LOG, row)
