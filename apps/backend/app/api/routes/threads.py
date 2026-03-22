from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.repositories import artifacts as artifact_repo
from app.db.repositories import messages as message_repo
from app.db.repositories import threads as thread_repo
from app.db.session import get_db
from app.schemas.artifacts import ArtifactResponse
from app.schemas.messages import MessageCreate, MessageResponse
from app.schemas.threads import ThreadCreate, ThreadResponse

router = APIRouter()


@router.post("/", response_model=ThreadResponse, status_code=201)
def create_thread(body: ThreadCreate, db: Session = Depends(get_db)):
    return thread_repo.create_thread(db, title=body.title)


@router.get("/", response_model=list[ThreadResponse])
def list_threads(db: Session = Depends(get_db)):
    return thread_repo.list_threads(db)


@router.get("/{thread_id}", response_model=ThreadResponse)
def get_thread(thread_id: UUID, db: Session = Depends(get_db)):
    thread = thread_repo.get_thread(db, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    return thread


@router.post("/{thread_id}/messages", response_model=MessageResponse, status_code=201)
def create_message(thread_id: UUID, body: MessageCreate, db: Session = Depends(get_db)):
    thread = thread_repo.get_thread(db, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    return message_repo.create_message(
        db, thread_id=thread_id, role=body.role, content=body.content
    )


@router.get("/{thread_id}/artifacts", response_model=list[ArtifactResponse])
def list_artifacts(thread_id: UUID, db: Session = Depends(get_db)):
    thread = thread_repo.get_thread(db, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    return artifact_repo.list_artifacts(db, thread_id=thread_id)
