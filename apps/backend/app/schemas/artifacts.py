from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ArtifactResponse(BaseModel):
    id: UUID
    thread_id: UUID
    message_id: UUID | None
    type: str
    title: str | None
    payload_json: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}
