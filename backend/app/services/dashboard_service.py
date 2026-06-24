from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, Role
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog
from app.models.customer import Customer
from app.schemas.dashboard import AppointmentMetrics, CustomerMetrics, DashboardMetrics

# "View reports" is an Administrator-only capability per project-spec.txt's
# role table — stylists/front desk only ever see their own scoped slice of
# customers/appointments, so cross-customer aggregate reporting is admin-only.
def _ensure_admin(user: CurrentUser) -> None:
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only administrators can view business reports")


def _default_range(
    start: datetime | None, end: datetime | None
) -> tuple[datetime, datetime]:
    resolved_end = end or datetime.now(timezone.utc)
    resolved_start = start or resolved_end - timedelta(days=30)
    return resolved_start, resolved_end


def _customer_metrics(db: Session, *, start: datetime, end: datetime) -> CustomerMetrics:
    new_leads = db.execute(
        select(func.count(Customer.id)).where(Customer.created_at >= start, Customer.created_at < end)
    ).scalar_one()

    # "Conversion" = a lead's first recorded move to consultation_scheduled,
    # the canonical next pipeline stage. Read from audit_logs rather than a
    # dedicated status-history table (not built yet — see project-plan.md
    # section 10) since every status change is already logged there.
    conversions = db.execute(
        select(func.count(func.distinct(AuditLog.entity_id))).where(
            AuditLog.action == "customer.update",
            AuditLog.entity_type == "customer",
            AuditLog.created_at >= start,
            AuditLog.created_at < end,
            AuditLog.metadata_["status"].as_string() == "consultation_scheduled",
        )
    ).scalar_one()

    active_customers = db.execute(
        select(func.count(Customer.id)).where(Customer.status == "active_customer")
    ).scalar_one()

    # "Returning" customers are modeled as those in ongoing maintenance —
    # i.e. customers who completed active treatment and keep coming back.
    returning_customers = db.execute(
        select(func.count(Customer.id)).where(Customer.status == "maintenance_customer")
    ).scalar_one()

    return CustomerMetrics(
        new_leads=new_leads,
        conversions=conversions,
        active_customers=active_customers,
        returning_customers=returning_customers,
    )


def _count_appointments(db: Session, *, start: datetime, end: datetime, status_filter: str | None = None) -> int:
    stmt = select(func.count(Appointment.id)).where(
        Appointment.scheduled_at >= start, Appointment.scheduled_at < end
    )
    if status_filter is not None:
        stmt = stmt.where(Appointment.status == status_filter)
    return db.execute(stmt).scalar_one()


def _appointment_metrics(db: Session, *, start: datetime, end: datetime) -> AppointmentMetrics:
    scheduled = _count_appointments(db, start=start, end=end)
    completed = _count_appointments(db, start=start, end=end, status_filter="completed")
    no_show = _count_appointments(db, start=start, end=end, status_filter="no_show")
    cancelled = _count_appointments(db, start=start, end=end, status_filter="cancelled")

    # Rate is computed over appointments that reached a final outcome
    # (completed/no-show/cancelled) — appointments still "scheduled" or
    # "confirmed" haven't happened yet and shouldn't count either way.
    resolved = completed + no_show + cancelled
    no_show_rate = round((no_show / resolved) * 100, 1) if resolved else 0.0

    return AppointmentMetrics(
        appointments_scheduled=scheduled,
        appointments_completed=completed,
        no_show_rate=no_show_rate,
    )


def get_dashboard_metrics(
    db: Session, *, user: CurrentUser, start: datetime | None, end: datetime | None
) -> DashboardMetrics:
    _ensure_admin(user)
    resolved_start, resolved_end = _default_range(start, end)
    return DashboardMetrics(
        range_start=resolved_start,
        range_end=resolved_end,
        customers=_customer_metrics(db, start=resolved_start, end=resolved_end),
        appointments=_appointment_metrics(db, start=resolved_start, end=resolved_end),
    )
