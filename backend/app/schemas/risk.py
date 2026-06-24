import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

RiskReason = Literal["overdue_appointment", "no_recent_contact", "stalled_lead"]


class RiskFlag(BaseModel):
    reason: RiskReason
    detail: str


class AtRiskCustomer(BaseModel):
    customer_id: uuid.UUID
    name: str
    status: str
    assigned_stylist_id: uuid.UUID | None
    flags: list[RiskFlag]


class RiskDetectionResponse(BaseModel):
    generated_at: datetime
    customers: list[AtRiskCustomer]
