import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

MessageDraftChannel = Literal["sms", "email"]
MessageDraftPurpose = Literal["appointment_reminder", "follow_up", "general"]


class MessageDraftRequest(BaseModel):
    customer_id: uuid.UUID
    channel: MessageDraftChannel
    purpose: MessageDraftPurpose
    instructions: str | None = None


class MessageDraftResponse(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    channel: MessageDraftChannel
    draft: str
    created_at: datetime
