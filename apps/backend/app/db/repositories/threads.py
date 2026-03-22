from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Thread


def create_thread(db: Session, *, title: str | None = None) -> Thread:
    thread = Thread(title=title)
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return thread


def get_thread(db: Session, thread_id: UUID) -> Thread | None:
    return db.get(Thread, thread_id)


def list_threads(db: Session, *, limit: int = 50, offset: int = 0) -> list[Thread]:
    stmt = select(Thread).order_by(Thread.updated_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())
