import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, model_validator

MessageChannel = Literal["sms", "email", "whatsapp"]
MessageDirection = Literal["outbound", "inbound"]
MessageStatus = Literal["queued", "sent", "delivered", "failed"]


class MessageTemplateCreate(BaseModel):
    name: str
    channel: MessageChannel
    subject: str | None = None
    body: str
    variables: dict[str, str] = {}


class MessageTemplateUpdate(BaseModel):
    name: str | None = None
    subject: str | None = None
    body: str | None = None
    variables: dict[str, str] | None = None


class MessageTemplateRead(BaseModel):
    id: uuid.UUID
    name: str
    channel: MessageChannel
    subject: str | None
    body: str
    variables: dict[str, str]
    created_at: datetime
    updated_at: datetime


class MessageSendRequest(BaseModel):
    channel: MessageChannel
    template_id: uuid.UUID | None = None
    content: str | None = None
    variables: dict[str, str] = {}

    @model_validator(mode="after")
    def require_template_or_content(self) -> "MessageSendRequest":
        if not self.template_id and not self.content:
            raise ValueError("Either template_id or content must be provided")
        return self


class MessageRead(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    channel: MessageChannel
    template_id: uuid.UUID | None
    direction: MessageDirection
    status: MessageStatus
    content: str
    sent_by: uuid.UUID | None
    created_at: datetime
