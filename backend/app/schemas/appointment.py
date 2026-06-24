import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

AppointmentType = Literal[
    "consultation", "wig_fitting", "follow_up", "maintenance_visit", "hair_restoration_session"
]
AppointmentStatus = Literal["scheduled", "confirmed", "completed", "cancelled", "no_show"]


class AppointmentCreate(BaseModel):
    customer_id: uuid.UUID
    stylist_id: uuid.UUID | None = None
    type: AppointmentType
    scheduled_at: datetime
    duration_minutes: int = 30


class AppointmentStatusUpdate(BaseModel):
    status: AppointmentStatus


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    stylist_id: uuid.UUID | None
    type: AppointmentType
    status: AppointmentStatus
    scheduled_at: datetime
    duration_minutes: int
    created_at: datetime
    updated_at: datetime
