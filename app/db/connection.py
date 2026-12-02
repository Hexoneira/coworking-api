from __future__ import annotations

from collections.abc import Generator, Sequence
from typing import Any

import psycopg
import psycopg.errors
from psycopg.rows import dict_row

from app.core.config import settings
from app.core.problem import AppError


def _conninfo() -> str:
    return settings.database_url.replace("postgresql+psycopg://", "postgresql://")


def connect() -> psycopg.Connection:
    try:
        return psycopg.connect(_conninfo(), row_factory=dict_row, autocommit=False)
    except psycopg.OperationalError as exc:
        raise AppError(
            503,
            "Service Unavailable",
            "La base de datos no está disponible en este momento",
            "DATABASE_UNAVAILABLE",
        ) from exc


def get_db() -> Generator[psycopg.Connection, None, None]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _translate(exc: psycopg.Error) -> AppError:
    if isinstance(exc, psycopg.errors.UniqueViolation):
        return AppError(409, "Conflict", "Ya existe un registro con esos datos (valor duplicado)", "UNIQUE_VIOLATION")
    if isinstance(exc, psycopg.errors.ForeignKeyViolation):
        return AppError(409, "Conflict", "El registro relacionado no existe", "FOREIGN_KEY_VIOLATION")
    if isinstance(exc, psycopg.errors.CheckViolation):
        return AppError(422, "Validation Error", "Los datos no cumplen una regla de validación de la base", "CHECK_VIOLATION")
    if isinstance(exc, psycopg.errors.NotNullViolation):
        return AppError(422, "Validation Error", "Falta un dato obligatorio", "NOT_NULL_VIOLATION")
    return AppError(500, "Internal Server Error", "Error interno del servidor", "INTERNAL_SERVER_ERROR")


def execute(conn: psycopg.Connection, sql: str, params: dict[str, Any] | Sequence[Any] | None = None) -> int:
    with conn.cursor() as cur:
        try:
            cur.execute(sql, params or (), prepare=True)
        except psycopg.Error as exc:
            raise _translate(exc) from exc
        return cur.rowcount


def fetch_all(conn: psycopg.Connection, sql: str, params: dict[str, Any] | Sequence[Any] | None = None) -> list[dict]:
    with conn.cursor() as cur:
        try:
            cur.execute(sql, params or (), prepare=True)
            return cur.fetchall()
        except psycopg.Error as exc:
            raise _translate(exc) from exc


def fetch_one(conn: psycopg.Connection, sql: str, params: dict[str, Any] | Sequence[Any] | None = None) -> dict | None:
    rows = fetch_all(conn, sql, params)
    return rows[0] if rows else None


def fetch_scalar(conn: psycopg.Connection, sql: str, params: dict[str, Any] | Sequence[Any] | None = None) -> Any:
    from psycopg.rows import tuple_row
    with conn.cursor(row_factory=tuple_row) as cur:
        try:
            cur.execute(sql, params or (), prepare=True)
            row = cur.fetchone()
        except psycopg.Error as exc:
            raise _translate(exc) from exc
        return row[0] if row else None


def lock_key(conn: psycopg.Connection, key: str) -> None:
    execute(conn, "SELECT pg_advisory_xact_lock(hashtextextended(%(k)s, 0))", {"k": key})
