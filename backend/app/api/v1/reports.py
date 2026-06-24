import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.report import ReportGenerateRequest, ReportRead
from app.services import report_service

router = APIRouter(prefix="/customers/{customer_id}/progress-report", tags=["reports"])


@router.post("")
def generate_progress_report(
    customer_id: uuid.UUID,
    payload: ReportGenerateRequest = ReportGenerateRequest(),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Response:
    pdf_bytes = report_service.generate_report(db, user=user, customer_id=customer_id, payload=payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="progress-report-{customer_id}.pdf"'},
    )


@router.get("", response_model=list[ReportRead])
def list_progress_reports(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[ReportRead]:
    return report_service.list_reports(db, user=user, customer_id=customer_id)
