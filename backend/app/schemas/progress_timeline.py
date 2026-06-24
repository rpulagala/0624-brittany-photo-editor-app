import uuid
from datetime import datetime
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

from app.schemas.appointment import AppointmentRead
from app.schemas.photo import PhotoRead


class TimelinePhotoEntry(BaseModel):
    entry_type: Literal["photo"] = "photo"
    occurred_at: datetime
    photo: PhotoRead


class TimelineAppointmentEntry(BaseModel):
    entry_type: Literal["appointment"] = "appointment"
    occurred_at: datetime
    appointment: AppointmentRead


TimelineEntry = Annotated[
    Union[TimelinePhotoEntry, TimelineAppointmentEntry], Field(discriminator="entry_type")
]


class ProgressTimelineResponse(BaseModel):
    customer_id: uuid.UUID
    entries: list[TimelineEntry]
