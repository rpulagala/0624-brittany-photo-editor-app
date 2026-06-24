import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.consultation_note import ConsultationNoteCreate, ConsultationNoteRead
from app.services import consultation_note_service

router = APIRouter(prefix="/customers/{customer_id}/consultation-notes", tags=["consultation-notes"])


@router.get("", response_model=list[ConsultationNoteRead])
def list_consultation_notes(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[ConsultationNoteRead]:
    return consultation_note_service.list_notes(db, user=user, customer_id=customer_id)


@router.post("", response_model=ConsultationNoteRead, status_code=status.HTTP_201_CREATED)
def create_consultation_note(
    customer_id: uuid.UUID,
    payload: ConsultationNoteCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> ConsultationNoteRead:
    return consultation_note_service.create_note(db, user=user, customer_id=customer_id, payload=payload)
