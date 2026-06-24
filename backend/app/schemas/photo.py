import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

PhotoCategory = Literal["before", "simulation", "result"]

SUBTYPES_BY_CATEGORY: dict[str, set[str]] = {
    "before": {"front", "left", "right", "top", "crown", "hairline_closeup"},
    "simulation": {"conservative", "moderate", "premium"},
    "result": {"month_1", "month_3", "month_6", "month_12", "follow_up"},
}


class PhotoUploadRequest(BaseModel):
    category: PhotoCategory
    subtype: str
    content_type: str = "image/jpeg"


class PresignedUploadResponse(BaseModel):
    upload_url: str
    storage_key: str
    expires_in: int


class PhotoConfirm(BaseModel):
    storage_key: str
    category: PhotoCategory
    subtype: str
    notes: str | None = None


class PhotoRead(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    category: PhotoCategory
    subtype: str
    uploaded_by: uuid.UUID
    upload_date: datetime
    notes: str | None
    view_url: str | None
