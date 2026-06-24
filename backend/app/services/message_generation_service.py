import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, Role
from app.integrations.ai import generate_text
from app.models.ai_output import AiOutput
from app.models.customer import Customer
from app.repositories import (
    ai_output_repository,
    appointment_repository,
    customer_repository,
    message_template_repository,
)
from app.schemas.message_draft import MessageDraftRequest, MessageDraftResponse

# Drafting is a helper for the "send messages" workflow, so it follows the
# same role boundary as actually sending (project-spec.txt: stylist "Send
# messages"; admin can do anything).
_DRAFT_ROLES = {Role.ADMIN, Role.STYLIST}

_PURPOSE_DESCRIPTIONS = {
    "appointment_reminder": "a reminder about their upcoming appointment",
    "follow_up": "a friendly follow-up check-in after a recent visit",
    "general": "a general outreach message",
}

_SYSTEM_PROMPT = (
    "You are a scheduling assistant for a hair restoration and wig studio. "
    "Draft a short, warm, professional message for the requested channel. "
    "Plain text only — no markdown, no subject line, no signature block. "
    "Keep SMS drafts under 320 characters. Keep email drafts under 150 words."
)


def _get_accessible_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer:
    customer = customer_repository.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def _ensure_can_draft(user: CurrentUser) -> None:
    if user.role not in _DRAFT_ROLES:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Role '{user.role}' cannot generate message drafts")


def _build_user_prompt(*, customer: Customer, db: Session, payload: MessageDraftRequest) -> str:
    lines = [
        f"Channel: {payload.channel}",
        f"Purpose: {_PURPOSE_DESCRIPTIONS[payload.purpose]}",
        f"Customer name: {customer.name}",
        f"Customer status: {customer.status}",
    ]
    if customer.hair_loss_stage:
        lines.append(f"Hair loss stage: {customer.hair_loss_stage}")
    if customer.treatment_interest:
        lines.append(f"Treatment interest: {customer.treatment_interest}")

    now = datetime.now(timezone.utc)
    upcoming = [
        a
        for a in appointment_repository.list_appointments_for_customer(db, customer_id=customer.id)
        if a.scheduled_at >= now and a.status in ("scheduled", "confirmed")
    ]
    if upcoming:
        next_appointment = min(upcoming, key=lambda a: a.scheduled_at)
        lines.append(
            f"Upcoming appointment: {next_appointment.type.replace('_', ' ')} on "
            f"{next_appointment.scheduled_at.strftime('%A, %B %d at %I:%M %p UTC')}"
        )

    # Use existing message_templates as a style guide for tone/length, per
    # project-plan.md section 8 — not substituted directly, just shown as examples.
    style_examples = [
        template.body
        for template in message_template_repository.list_templates(db)
        if template.channel == payload.channel
    ][:2]
    if style_examples:
        lines.append("Style examples from this clinic's existing templates:")
        lines.extend(f"- {example}" for example in style_examples)

    if payload.instructions:
        lines.append(f"Additional instructions from staff: {payload.instructions}")

    return "\n".join(lines)


def generate_draft(
    db: Session, *, user: CurrentUser, payload: MessageDraftRequest
) -> MessageDraftResponse:
    _ensure_can_draft(user)
    customer = _get_accessible_customer(db, user=user, customer_id=payload.customer_id)

    user_prompt = _build_user_prompt(customer=customer, db=db, payload=payload)
    draft_text = generate_text(system_prompt=_SYSTEM_PROMPT, user_prompt=user_prompt)

    output = AiOutput(
        customer_id=customer.id,
        type="message_draft",
        input_ref=f"channel={payload.channel};purpose={payload.purpose}",
        output=draft_text,
        created_by=user.id,
    )
    ai_output_repository.create_output(db, output=output)
    db.commit()

    return MessageDraftResponse(
        id=output.id,
        customer_id=customer.id,
        channel=payload.channel,
        draft=draft_text,
        created_at=output.created_at,
    )
