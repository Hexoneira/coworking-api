"""Test configuration and fixtures for coworking-api tests."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://coworking:coworking@localhost:5432/coworking")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("SECURE_COOKIES", "false")

import fakeredis.aioredis

import pytest

_fake_redis: fakeredis.aioredis.FakeRedis | None = None


def _get_fake_redis() -> fakeredis.aioredis.FakeRedis:
    global _fake_redis
    if _fake_redis is None:
        _fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    return _fake_redis


import app.core.redis as core_redis

original_get_redis = core_redis.get_redis


def patched_get_redis() -> fakeredis.aioredis.FakeRedis:
    return _get_fake_redis()


core_redis.get_redis = patched_get_redis


async def _cleanup_postgres(clean_seed_data: bool = False):
    from sqlalchemy import create_engine, text
    from app.core.config import settings
    
    engine = create_engine(settings.database_url)
    with engine.connect() as conn:
        conn.execute(text('DELETE FROM "ReservaEspacio" WHERE id_reserva LIKE \'RES-%\''))
        conn.execute(text('DELETE FROM "Visita" WHERE id_invitacion LIKE \'V-%\''))
        conn.execute(text('DELETE FROM invitation_meta WHERE invitation_id LIKE \'V-%\''))
        conn.execute(text('DELETE FROM "Prestamo" WHERE id_prestamo LIKE \'P-%\''))
        conn.execute(text('DELETE FROM "Incidente" WHERE id_multa LIKE \'M-%\''))
        conn.execute(text('DELETE FROM "AccesoMiembro" WHERE id_acceso LIKE \'A-%\''))
        
        if clean_seed_data:
            conn.execute(text("""
                UPDATE "Incidente" 
                SET id_visita_relacionada = NULL 
                WHERE id_visita_relacionada IN (
                    SELECT id_invitacion FROM "Visita" WHERE estado IN ('Pendiente','En curso')
                )
            """))
            conn.execute(text("DELETE FROM invitation_meta WHERE invitation_id IN (SELECT id_invitacion FROM \"Visita\" WHERE estado IN ('Pendiente','En curso'))"))
            conn.execute(text("DELETE FROM \"Visita\" WHERE estado IN ('Pendiente','En curso')"))
            
            conn.execute(text("""
                UPDATE "Incidente" 
                SET id_prestamo_relacionado = NULL 
                WHERE id_prestamo_relacionado IN (
                    SELECT id_prestamo FROM "Prestamo" WHERE devolucion_real IS NULL
                )
            """))
            conn.execute(text('DELETE FROM "Prestamo" WHERE devolucion_real IS NULL'))
            
            conn.execute(text("""
                UPDATE "Elemento" 
                SET id_estado_elemento = 'EELE01' 
                WHERE id_estado_elemento = 'EELE02' 
                AND id_elemento NOT IN (
                    SELECT id_elemento FROM "Prestamo" WHERE devolucion_real IS NULL
                )
            """))
        
        conn.commit()


@pytest.fixture(scope="session", autouse=True)
async def setup_test_env():
    await _cleanup_postgres(clean_seed_data=True)
    yield
    global _fake_redis
    if _fake_redis:
        await _fake_redis.flushall()
        await _fake_redis.aclose()
        _fake_redis = None


@pytest.fixture(autouse=True)
async def clean_redis():
    r = _get_fake_redis()
    await r.flushall()
    yield
    await r.flushall()


@pytest.fixture(autouse=True)
async def clean_test_data():
    yield
    await _cleanup_postgres()