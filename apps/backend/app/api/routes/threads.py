from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/")
async def list_threads():
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("/{thread_id}")
async def get_thread(thread_id: str):
    raise HTTPException(status_code=501, detail="Not implemented")


@router.post("/{thread_id}/messages")
async def create_message(thread_id: str):
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("/{thread_id}/artifacts")
async def list_artifacts(thread_id: str):
    raise HTTPException(status_code=501, detail="Not implemented")
