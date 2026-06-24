import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, Role
from app.models.appointment import Appointment
from app.models.customer import Customer


def list_appointments(
    db: Session, *, user: CurrentUser, start: datetime | None = None, end: datetime | None = None
) -> list[Appointment]:
    stmt = select(Appointment)
    if start is not None:
        stmt = stmt.where(Appointment.scheduled_at >= start)
    if end is not None:
        stmt = stmt.where(Appointment.scheduled_at <= end)
    if user.role == Role.STYLIST:
        stmt = stmt.where(Appointment.stylist_id == user.id)
    elif user.role == Role.CUSTOMER:
        stmt = stmt.join(Customer, Customer.id == Appointment.customer_id).where(
            Customer.user_id == user.id
        )
    return list(db.execute(stmt.order_by(Appointment.scheduled_at)).scalars())


def list_appointments_for_customer(db: Session, *, customer_id: uuid.UUID) -> list[Appointment]:
    """All appointments for a customer regardless of which stylist they're
    assigned to — used by the progress timeline, where the customer-level
    access check (admin/assigned-stylist/self) already gates visibility."""
    stmt = (
        select(Appointment)
        .where(Appointment.customer_id == customer_id)
        .order_by(Appointment.scheduled_at)
    )
    return list(db.execute(stmt).scalars())


def create_appointment(db: Session, *, appointment: Appointment) -> Appointment:
    db.add(appointment)
    db.flush()
    return appointment


def get_appointment(db: Session, *, appointment_id: uuid.UUID) -> Appointment | None:
    return db.get(Appointment, appointment_id)
