from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.message_draft import MessageDraftRequest, MessageDraftResponse
from app.services import message_generation_service

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/message-draft", response_model=MessageDraftResponse)
def generate_message_draft(
    payload: MessageDraftRequest,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> MessageDraftResponse:
    return message_generation_service.generate_draft(db, user=user, payload=payload)
