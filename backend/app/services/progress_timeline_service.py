import uuid

from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.repositories import appointment_repository
from app.schemas.appointment import AppointmentRead
from app.schemas.progress_timeline import (
    ProgressTimelineResponse,
    TimelineAppointmentEntry,
    TimelinePhotoEntry,
)
from app.services import photo_service


def get_progress_timeline(
    db: Session, *, user: CurrentUser, customer_id: uuid.UUID
) -> ProgressTimelineResponse:
    # photo_service.list_photos already enforces the same customer-level
    # access rules (admin/assigned-stylist/self) this endpoint needs, and
    # raises 404 on no access — no need to duplicate that check here.
    photos = photo_service.list_photos(db, user=user, customer_id=customer_id)
    appointments = appointment_repository.list_appointments_for_customer(db, customer_id=customer_id)

    entries: list[TimelinePhotoEntry | TimelineAppointmentEntry] = [
        TimelinePhotoEntry(occurred_at=photo.upload_date, photo=photo) for photo in photos
    ] + [
        TimelineAppointmentEntry(
            occurred_at=appointment.scheduled_at,
            appointment=AppointmentRead.model_validate(appointment),
        )
        for appointment in appointments
    ]
    entries.sort(key=lambda entry: entry.occurred_at)

    return ProgressTimelineResponse(customer_id=customer_id, entries=entries)
