import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_role
from app.schemas.appointment import AppointmentCreate, AppointmentRead, AppointmentStatusUpdate
from app.services import appointment_service

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("", response_model=list[AppointmentRead])
def list_appointments(
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[AppointmentRead]:
    return appointment_service.list_appointments(db, user=user, start=start, end=end)


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_role(Role.ADMIN, Role.FRONT_DESK, Role.STYLIST)),
) -> AppointmentRead:
    return appointment_service.create_appointment(db, user=user, payload=payload)


@router.patch("/{appointment_id}/status", response_model=AppointmentRead)
def update_appointment_status(
    appointment_id: uuid.UUID,
    payload: AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_role(Role.ADMIN, Role.FRONT_DESK, Role.STYLIST)),
) -> AppointmentRead:
    appointment = appointment_service.get_appointment(db, appointment_id=appointment_id)
    if appointment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    return appointment_service.update_status(db, user=user, appointment=appointment, status=payload.status)
