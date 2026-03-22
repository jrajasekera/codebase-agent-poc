from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Message, Thread


def create_message(db: Session, *, thread_id: UUID, role: str, content: str) -> Message:
    message = Message(thread_id=thread_id, role=role, content=content)
    db.add(message)

    # Touch the thread's updated_at (use func.now() since message.created_at
    # is a server_default and is None until the INSERT is flushed)
    thread = db.get(Thread, thread_id)
    if thread is not None:
        thread.updated_at = func.now()

    db.commit()
    db.refresh(message)
    return message


def list_messages(db: Session, *, thread_id: UUID) -> list[Message]:
    stmt = select(Message).where(Message.thread_id == thread_id).order_by(Message.created_at)
    return list(db.scalars(stmt).all())
