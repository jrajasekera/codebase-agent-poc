from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Artifact


def list_artifacts(db: Session, *, thread_id: UUID) -> list[Artifact]:
    stmt = select(Artifact).where(Artifact.thread_id == thread_id).order_by(Artifact.created_at)
    return list(db.scalars(stmt).all())
