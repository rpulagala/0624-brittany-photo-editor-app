import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser, Role
from app.models.message import MessageTemplate
from app.repositories import message_template_repository
from app.schemas.message import MessageTemplateCreate, MessageTemplateUpdate

# "Configure messaging templates" is an Administrator-only capability per
# project-spec.txt's role table; other staff roles can read templates
# (they need them to compose/send messages) but not edit them.
STAFF_ROLES = {Role.ADMIN, Role.STYLIST, Role.FRONT_DESK}


def _ensure_staff(user: CurrentUser) -> None:
    if user.role not in STAFF_ROLES:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Customers cannot manage message templates")


def _ensure_admin(user: CurrentUser) -> None:
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only administrators can configure message templates")


def list_templates(db: Session, *, user: CurrentUser) -> list[MessageTemplate]:
    _ensure_staff(user)
    return message_template_repository.list_templates(db)


def get_template(db: Session, *, user: CurrentUser, template_id: uuid.UUID) -> MessageTemplate:
    _ensure_staff(user)
    template = message_template_repository.get_template(db, template_id=template_id)
    if template is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    return template


def create_template(
    db: Session, *, user: CurrentUser, payload: MessageTemplateCreate
) -> MessageTemplate:
    _ensure_admin(user)
    template = MessageTemplate(**payload.model_dump(), created_by=user.id)
    message_template_repository.create_template(db, template=template)
    record_audit_event(
        db,
        actor_id=user.id,
        action="message_template.create",
        entity_type="message_template",
        entity_id=str(template.id),
    )
    db.commit()
    return template


def update_template(
    db: Session, *, user: CurrentUser, template_id: uuid.UUID, payload: MessageTemplateUpdate
) -> MessageTemplate:
    _ensure_admin(user)
    template = message_template_repository.get_template(db, template_id=template_id)
    if template is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(template, field, value)
    record_audit_event(
        db,
        actor_id=user.id,
        action="message_template.update",
        entity_type="message_template",
        entity_id=str(template.id),
        metadata=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    return template


def delete_template(db: Session, *, user: CurrentUser, template_id: uuid.UUID) -> None:
    _ensure_admin(user)
    template = message_template_repository.get_template(db, template_id=template_id)
    if template is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    message_template_repository.delete_template(db, template=template)
    record_audit_event(
        db,
        actor_id=user.id,
        action="message_template.delete",
        entity_type="message_template",
        entity_id=str(template_id),
    )
    db.commit()
