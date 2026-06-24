"""Customer risk detection — project-spec.txt lists this under "AI Assistant
Features", but the underlying signals (overdue appointments, no response,
stalled pipeline) are deterministic facts derivable from existing data, not
generative tasks. No AI provider is configured yet (see project-plan.md
section 13), so this is implemented as a rules engine rather than an LLM
call — the output (a list of at-risk customers with reasons) is what
matters, and a heuristic gets there without a new external dependency.
"""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, Role
from app.models.appointment import Appointment
from app.models.message import Message
from app.repositories import customer_repository
from app.schemas.risk import AtRiskCustomer, RiskDetectionResponse, RiskFlag

# A lead/consultation-scheduled customer who hasn't progressed in this many
# days, with nothing booked, is flagged as at risk of dropping off.
STALLED_PIPELINE_DAYS = 14

_UNRESOLVED_STATUSES = ("scheduled", "confirmed")


def _ensure_staff(user: CurrentUser) -> None:
    if user.role == Role.CUSTOMER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Customers cannot view risk detection")


def _overdue_appointments_by_customer(
    db: Session, *, customer_ids: list[uuid.UUID], now: datetime
) -> dict[uuid.UUID, datetime]:
    """Appointments whose time has passed but were never marked
    completed/cancelled/no-show — earliest such appointment per customer."""
    if not customer_ids:
        return {}
    stmt = (
        select(Appointment.customer_id, func.min(Appointment.scheduled_at))
        .where(
            Appointment.customer_id.in_(customer_ids),
            Appointment.status.in_(_UNRESOLVED_STATUSES),
            Appointment.scheduled_at < now,
        )
        .group_by(Appointment.customer_id)
    )
    return dict(db.execute(stmt).all())


def _customers_with_upcoming_appointment(
    db: Session, *, customer_ids: list[uuid.UUID], now: datetime
) -> set[uuid.UUID]:
    if not customer_ids:
        return set()
    stmt = (
        select(Appointment.customer_id)
        .where(
            Appointment.customer_id.in_(customer_ids),
            Appointment.status.in_(_UNRESOLVED_STATUSES),
            Appointment.scheduled_at >= now,
        )
        .distinct()
    )
    return set(db.execute(stmt).scalars())


def _no_recent_contact_by_customer(
    db: Session, *, customer_ids: list[uuid.UUID]
) -> dict[uuid.UUID, datetime]:
    """Customers who were messaged but have no inbound reply logged after
    that outreach. (No inbound channel — SMS/email reply webhooks — is wired
    up yet, so today every outreached customer trips this; that's an honest
    reflection of what the system can currently observe, not a bug.)"""
    if not customer_ids:
        return {}

    last_outbound = dict(
        db.execute(
            select(Message.customer_id, func.max(Message.created_at))
            .where(Message.customer_id.in_(customer_ids), Message.direction == "outbound")
            .group_by(Message.customer_id)
        ).all()
    )
    last_inbound = dict(
        db.execute(
            select(Message.customer_id, func.max(Message.created_at))
            .where(Message.customer_id.in_(customer_ids), Message.direction == "inbound")
            .group_by(Message.customer_id)
        ).all()
    )

    flagged = {}
    for customer_id, outbound_at in last_outbound.items():
        inbound_at = last_inbound.get(customer_id)
        if inbound_at is None or inbound_at < outbound_at:
            flagged[customer_id] = outbound_at
    return flagged


def detect_risks(db: Session, *, user: CurrentUser) -> RiskDetectionResponse:
    _ensure_staff(user)
    now = datetime.now(timezone.utc)

    # Reuses the same role scoping as the customer list itself — a stylist
    # only ever sees risk flags for their own assigned customers.
    customers = customer_repository.list_customers(db, user=user)
    customer_ids = [customer.id for customer in customers]

    overdue = _overdue_appointments_by_customer(db, customer_ids=customer_ids, now=now)
    has_upcoming = _customers_with_upcoming_appointment(db, customer_ids=customer_ids, now=now)
    no_contact = _no_recent_contact_by_customer(db, customer_ids=customer_ids)

    results: list[AtRiskCustomer] = []
    for customer in customers:
        flags: list[RiskFlag] = []

        if customer.id in overdue:
            days = (now - overdue[customer.id]).days
            flags.append(
                RiskFlag(
                    reason="overdue_appointment",
                    detail=f"Appointment on {overdue[customer.id].date()} was never marked resolved ({days}d ago)",
                )
            )

        if customer.id in no_contact:
            days = (now - no_contact[customer.id]).days
            flags.append(
                RiskFlag(
                    reason="no_recent_contact",
                    detail=f"No reply logged since last outreach {days}d ago",
                )
            )

        if (
            customer.status in ("lead", "consultation_scheduled")
            and customer.created_at < now - timedelta(days=STALLED_PIPELINE_DAYS)
            and customer.id not in has_upcoming
        ):
            days = (now - customer.created_at).days
            flags.append(
                RiskFlag(
                    reason="stalled_lead",
                    detail=f"Still '{customer.status}' after {days}d with nothing booked",
                )
            )

        if flags:
            results.append(
                AtRiskCustomer(
                    customer_id=customer.id,
                    name=customer.name,
                    status=customer.status,
                    assigned_stylist_id=customer.assigned_stylist_id,
                    flags=flags,
                )
            )

    return RiskDetectionResponse(generated_at=now, customers=results)
