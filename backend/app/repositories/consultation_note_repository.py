import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.consultation_note import ConsultationNote


def list_notes_for_customer(db: Session, *, customer_id: uuid.UUID) -> list[ConsultationNote]:
    stmt = (
        select(ConsultationNote)
        .where(ConsultationNote.customer_id == customer_id)
        .order_by(ConsultationNote.created_at.desc())
    )
    return list(db.execute(stmt).scalars())


def create_note(db: Session, *, note: ConsultationNote) -> ConsultationNote:
    db.add(note)
    db.flush()
    return note
