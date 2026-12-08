
from fastapi import APIRouter
from sqlalchemy import text
from redis import Redis

from app.config import settings
from app.db.postgres import engine
from app.db.mongo import client


router = APIRouter()


@router.get("/health")
async def health() -> dict:
    checks = {
        "api": "ok",
        "postgres": "error",
        "mongodb": "error",
        "redis": "error",
    }

    # Check PostgreSQL
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception:
        checks["postgres"] = "error"

    # Check MongoDB
    try:
        client.admin.command("ping")
        checks["mongodb"] = "ok"
    except Exception:
        checks["mongodb"] = "error"

    # Check Redis
    try:
        redis_client = Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=3,
            socket_timeout=3,
        )
        redis_client.ping()
        checks["redis"] = "ok"
        redis_client.close()
    except Exception:
        checks["redis"] = "error"

    overall = (
        "ok"
        if all(status == "ok" for status in checks.values())
        else "degraded"
    )

    return {
        "status": overall,
        "checks": checks,
    }
