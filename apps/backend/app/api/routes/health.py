from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db.session import engine

router = APIRouter()


@router.get("/health")
def healthcheck():
    return {"ok": True}


@router.get("/health/ready")
def readiness():
    """Readiness check — verifies the app can reach the database."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"ok": False, "db": "unreachable"},
        )
    return {"ok": True, "db": "connected"}
