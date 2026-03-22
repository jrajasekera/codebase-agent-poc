from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import engine

router = APIRouter()


@router.get("/health")
def healthcheck():
    return {"ok": True}


@router.get("/health/ready")
def readiness():
    """Readiness check — verifies the app can reach the database."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"ok": True, "db": "connected"}
