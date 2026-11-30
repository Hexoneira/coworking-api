from fastapi import APIRouter
from sqlalchemy import text

from app.core.problem import AppError
from app.core.redis import redis_ping
from app.db.session import SessionLocal

router = APIRouter()


@router.get("/health/live")
async def live():
    return {"status": "ok"}


@router.get("/health/ready")
async def ready():
    db_ok = False
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False
    redis_ok = await redis_ping()
    if not db_ok or not redis_ok:
        raise AppError(503, "Service Unavailable", "Dependencias no listas", "SERVICE_UNAVAILABLE", errors=[{"field": "db", "message": str(db_ok)}, {"field": "redis", "message": str(redis_ok)}])
    return {
        "status": "ok",
        "checks": {
            "database": {"status": "up"},
            "sessionStore": {"status": "up"},
        },
    }
