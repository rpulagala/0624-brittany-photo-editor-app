import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.message import MessageTemplateCreate, MessageTemplateRead, MessageTemplateUpdate
from app.services import message_template_service

router = APIRouter(prefix="/message-templates", tags=["message-templates"])


@router.get("", response_model=list[MessageTemplateRead])
def list_templates(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[MessageTemplateRead]:
    return message_template_service.list_templates(db, user=user)


@router.post("", response_model=MessageTemplateRead, status_code=status.HTTP_201_CREATED)
def create_template(
    payload: MessageTemplateCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> MessageTemplateRead:
    return message_template_service.create_template(db, user=user, payload=payload)


@router.get("/{template_id}", response_model=MessageTemplateRead)
def get_template(
    template_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> MessageTemplateRead:
    return message_template_service.get_template(db, user=user, template_id=template_id)


@router.patch("/{template_id}", response_model=MessageTemplateRead)
def update_template(
    template_id: uuid.UUID,
    payload: MessageTemplateUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> MessageTemplateRead:
    return message_template_service.update_template(
        db, user=user, template_id=template_id, payload=payload
    )


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(
    template_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> None:
    message_template_service.delete_template(db, user=user, template_id=template_id)
