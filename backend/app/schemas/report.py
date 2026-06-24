import uuid
from datetime import datetime

from pydantic import BaseModel


class ReportGenerateRequest(BaseModel):
    recommendations: str | None = None


class ReportRead(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    generated_by: uuid.UUID
    created_at: datetime
    download_url: str | None
