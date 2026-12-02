"""Aplica un archivo .sql (varias sentencias, sin parámetros) con psycopg.

Uso:
    .venv/Scripts/python -m app.scripts.apply_sql db/reference/avance_2/esquema_coworking.sql
    .venv/Scripts/python -m app.scripts.apply_sql db/reference/avance_2/poblar_coworking.sql
    .venv/Scripts/python -m app.scripts.apply_sql db/reference/avance_2/vistas_permisos_coworking.sql

La cadena de conexión sale de DATABASE_URL (variable de entorno o .env, nunca del código).
"""
from __future__ import annotations

import sys
from pathlib import Path

from app.db.connection import connect


REPO_ROOT = Path(__file__).resolve().parents[2]
ALLOWED_DIRS = ("db",)


def apply_sql_file(path: str) -> int:
    target = (REPO_ROOT / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
    if not any(target.is_relative_to(REPO_ROOT / d) for d in ALLOWED_DIRS):
        raise SystemExit(f"Ruta fuera de {ALLOWED_DIRS}: {path}")
    sql = target.read_text(encoding="utf-8")
    conn = connect()
    try:
        info = conn.info
        print(f"Destino: host={info.host} dbname={info.dbname} user={info.user}")
        assert info.dbname != "neondb" or "esquema_coworking" not in path, "Nunca apliques esquema_ (hace drops) sobre Neon; usa la BD local"
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
        print(f"OK: {path} aplicado ({len(sql)} caracteres)")
        return 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Uso: python -m app.scripts.apply_sql <archivo.sql>")
    raise SystemExit(apply_sql_file(sys.argv[1]))
