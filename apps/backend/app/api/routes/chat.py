from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.post("/stream")
async def chat_stream():
    """Deprecated: Use /api/copilotkit endpoint instead (CopilotKit AG-UI protocol)."""
    return JSONResponse(
        status_code=410,
        content={"detail": "Use /api/copilotkit endpoint instead"},
    )
