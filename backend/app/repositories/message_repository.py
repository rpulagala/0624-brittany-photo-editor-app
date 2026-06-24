import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.message import Message


def list_messages_for_customer(db: Session, *, customer_id: uuid.UUID) -> list[Message]:
    stmt = (
        select(Message).where(Message.customer_id == customer_id).order_by(Message.created_at.desc())
    )
    return list(db.execute(stmt).scalars())


def create_message(db: Session, *, message: Message) -> Message:
    db.add(message)
    db.flush()
    return message
