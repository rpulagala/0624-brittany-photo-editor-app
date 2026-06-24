import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser
from app.models.appointment import Appointment
from app.repositories import appointment_repository
from app.schemas.appointment import AppointmentCreate


def list_appointments(
    db: Session, *, user: CurrentUser, start: datetime | None, end: datetime | None
) -> list[Appointment]:
    return appointment_repository.list_appointments(db, user=user, start=start, end=end)


def create_appointment(db: Session, *, user: CurrentUser, payload: AppointmentCreate) -> Appointment:
    appointment = Appointment(**payload.model_dump(), created_by=user.id)
    appointment_repository.create_appointment(db, appointment=appointment)
    record_audit_event(
        db,
        actor_id=user.id,
        action="appointment.create",
        entity_type="appointment",
        entity_id=str(appointment.id),
    )
    db.commit()
    return appointment


def update_status(
    db: Session, *, user: CurrentUser, appointment: Appointment, status: str
) -> Appointment:
    appointment.status = status
    record_audit_event(
        db,
        actor_id=user.id,
        action="appointment.status_change",
        entity_type="appointment",
        entity_id=str(appointment.id),
        metadata={"status": status},
    )
    db.commit()
    return appointment


def get_appointment(db: Session, *, appointment_id: uuid.UUID) -> Appointment | None:
    return appointment_repository.get_appointment(db, appointment_id=appointment_id)
