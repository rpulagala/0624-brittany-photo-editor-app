import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.message import MessageTemplate


def list_templates(db: Session) -> list[MessageTemplate]:
    return list(db.execute(select(MessageTemplate).order_by(MessageTemplate.name)).scalars())


def get_template(db: Session, *, template_id: uuid.UUID) -> MessageTemplate | None:
    return db.get(MessageTemplate, template_id)


def create_template(db: Session, *, template: MessageTemplate) -> MessageTemplate:
    db.add(template)
    db.flush()
    return template


def delete_template(db: Session, *, template: MessageTemplate) -> None:
    db.delete(template)
