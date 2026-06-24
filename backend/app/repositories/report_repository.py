import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.report import Report


def list_reports_for_customer(db: Session, *, customer_id: uuid.UUID) -> list[Report]:
    stmt = (
        select(Report).where(Report.customer_id == customer_id).order_by(Report.created_at.desc())
    )
    return list(db.execute(stmt).scalars())


def create_report(db: Session, *, report: Report) -> Report:
    db.add(report)
    db.flush()
    return report
