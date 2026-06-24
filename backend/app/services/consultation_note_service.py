import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser, Role
from app.models.consultation_note import ConsultationNote
from app.models.customer import Customer
from app.repositories import appointment_repository, consultation_note_repository, customer_repository
from app.schemas.consultation_note import ConsultationNoteCreate

# "Add consultation notes" is a Hair Stylist capability per
# project-spec.txt's role table; admin can do anything. Front desk and
# customers can neither view nor create — these are internal clinical
# notes, unlike photos/messages which the spec explicitly makes
# customer-visible.
_CREATE_ROLES = {Role.ADMIN, Role.STYLIST}


def _get_accessible_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer:
    if user.role == Role.CUSTOMER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Customers cannot view consultation notes")
    customer = customer_repository.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def list_notes(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> list[ConsultationNote]:
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    return consultation_note_repository.list_notes_for_customer(db, customer_id=customer_id)


def create_note(
    db: Session, *, user: CurrentUser, customer_id: uuid.UUID, payload: ConsultationNoteCreate
) -> ConsultationNote:
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    if user.role not in _CREATE_ROLES:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, f"Role '{user.role}' cannot add consultation notes"
        )

    if payload.appointment_id is not None:
        appointment = appointment_repository.get_appointment(db, appointment_id=payload.appointment_id)
        if appointment is None or appointment.customer_id != customer_id:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "appointment_id does not belong to this customer"
            )

    note = ConsultationNote(
        customer_id=customer_id,
        appointment_id=payload.appointment_id,
        author_id=user.id,
        content=payload.content,
    )
    consultation_note_repository.create_note(db, note=note)
    record_audit_event(
        db,
        actor_id=user.id,
        action="consultation_note.create",
        entity_type="consultation_note",
        entity_id=str(note.id),
    )
    db.commit()
    return note
