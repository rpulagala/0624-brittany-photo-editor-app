import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser, Role
from app.integrations.email import send_email
from app.integrations.messaging_errors import MessagingNotConfiguredError
from app.integrations.sms import send_sms
from app.models.customer import Customer
from app.models.message import Message, MessageTemplate
from app.repositories import customer_repository, message_repository, message_template_repository
from app.schemas.message import MessageSendRequest

# "Send messages" is a Hair Stylist capability per project-spec.txt; admin
# can do anything. Front desk/customers cannot send.
SEND_ROLES = {Role.ADMIN, Role.STYLIST}

_TEMPLATE_VAR_PATTERN = re.compile(r"\{\{(\w+)\}\}")


def _get_accessible_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer:
    customer = customer_repository.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def _render(text: str, context: dict[str, str]) -> str:
    return _TEMPLATE_VAR_PATTERN.sub(lambda m: context.get(m.group(1), m.group(0)), text)


def _build_content(
    *, customer: Customer, template: MessageTemplate | None, payload: MessageSendRequest
) -> tuple[str, str | None]:
    context = {
        "customer_name": customer.name,
        "customer_phone": customer.phone or "",
        "customer_email": customer.email or "",
        **payload.variables,
    }
    if template is not None:
        content = _render(template.body, context)
        subject = _render(template.subject, context) if template.subject else None
        return content, subject
    return _render(payload.content or "", context), None


def send_message(
    db: Session, *, user: CurrentUser, customer_id: uuid.UUID, payload: MessageSendRequest
) -> Message:
    if user.role not in SEND_ROLES:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Role '{user.role}' cannot send messages")

    customer = _get_accessible_customer(db, user=user, customer_id=customer_id)

    template: MessageTemplate | None = None
    if payload.template_id is not None:
        template = message_template_repository.get_template(db, template_id=payload.template_id)
        if template is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
        if template.channel != payload.channel:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Template channel '{template.channel}' does not match requested channel '{payload.channel}'",
            )

    if payload.channel == "sms" and not customer.phone:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Customer has no phone number on file")
    if payload.channel == "email" and not customer.email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Customer has no email address on file")
    if payload.channel == "whatsapp":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "WhatsApp sending is not available yet")

    content, subject = _build_content(customer=customer, template=template, payload=payload)

    message = Message(
        customer_id=customer_id,
        channel=payload.channel,
        template_id=template.id if template else None,
        direction="outbound",
        status="queued",
        content=content,
        sent_by=user.id,
    )
    message_repository.create_message(db, message=message)

    try:
        if payload.channel == "sms":
            send_sms(to=customer.phone, body=content)
        else:
            send_email(to=customer.email, subject=subject or "A message from your stylist", html_content=content)
        message.status = "sent"
    except MessagingNotConfiguredError:
        message.status = "failed"
        record_audit_event(
            db,
            actor_id=user.id,
            action="message.send_failed",
            entity_type="message",
            entity_id=str(message.id),
            metadata={"reason": "messaging_not_configured"},
        )
        db.commit()
        raise

    record_audit_event(
        db,
        actor_id=user.id,
        action="message.send",
        entity_type="message",
        entity_id=str(message.id),
        metadata={"channel": payload.channel},
    )
    db.commit()
    return message


def list_messages(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> list[Message]:
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    return message_repository.list_messages_for_customer(db, customer_id=customer_id)
