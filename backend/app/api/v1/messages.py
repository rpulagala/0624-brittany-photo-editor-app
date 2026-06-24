import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.message import MessageRead, MessageSendRequest
from app.services import message_service

router = APIRouter(prefix="/customers/{customer_id}/messages", tags=["messages"])


@router.get("", response_model=list[MessageRead])
def list_messages(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[MessageRead]:
    return message_service.list_messages(db, user=user, customer_id=customer_id)


@router.post("", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
def send_message(
    customer_id: uuid.UUID,
    payload: MessageSendRequest,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> MessageRead:
    return message_service.send_message(db, user=user, customer_id=customer_id, payload=payload)
