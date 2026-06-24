import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

CustomerStatus = Literal[
    "lead", "consultation_scheduled", "active_customer", "maintenance_customer", "inactive_customer"
]


class CustomerCreate(BaseModel):
    name: str
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    date_of_birth: date | None = None
    referral_source: str | None = None
    consultation_date: date | None = None
    hair_loss_stage: str | None = None
    treatment_interest: str | None = None
    notes: str | None = None
    assigned_stylist_id: uuid.UUID | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    date_of_birth: date | None = None
    referral_source: str | None = None
    consultation_date: date | None = None
    hair_loss_stage: str | None = None
    treatment_interest: str | None = None
    status: CustomerStatus | None = None
    notes: str | None = None
    assigned_stylist_id: uuid.UUID | None = None


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    phone: str | None
    email: str | None
    address: str | None
    date_of_birth: date | None
    referral_source: str | None
    consultation_date: date | None
    hair_loss_stage: str | None
    treatment_interest: str | None
    status: CustomerStatus
    notes: str | None
    assigned_stylist_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
