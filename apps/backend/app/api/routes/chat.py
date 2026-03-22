from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.post("/stream")
async def chat_stream():
    raise HTTPException(status_code=501, detail="Not implemented")
