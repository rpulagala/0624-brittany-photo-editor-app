import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ConsultationNoteCreate(BaseModel):
    content: str
    appointment_id: uuid.UUID | None = None


class ConsultationNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    appointment_id: uuid.UUID | None
    author_id: uuid.UUID
    content: str
    created_at: datetime
