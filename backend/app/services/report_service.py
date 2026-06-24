import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser, Role
from app.integrations.pdf import build_progress_report_pdf
from app.integrations.storage import StorageNotConfiguredError, generate_presigned_get_url, upload_bytes
from app.models.customer import Customer
from app.models.report import Report
from app.repositories import customer_repository, report_repository
from app.schemas.report import ReportGenerateRequest, ReportRead
from app.services import consultation_note_service, progress_timeline_service

PRESIGN_EXPIRES_IN = 300


def _get_accessible_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer:
    # Reports bundle consultation notes, which are staff-only content
    # (see consultation_note_service) — so report access follows the same
    # boundary rather than the customer-visible progress-timeline rules.
    if user.role == Role.CUSTOMER:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Customers cannot generate or view progress reports"
        )
    customer = customer_repository.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def generate_report(
    db: Session, *, user: CurrentUser, customer_id: uuid.UUID, payload: ReportGenerateRequest
) -> bytes:
    customer = _get_accessible_customer(db, user=user, customer_id=customer_id)

    timeline = progress_timeline_service.get_progress_timeline(db, user=user, customer_id=customer_id)
    notes = consultation_note_service.list_notes(db, user=user, customer_id=customer_id)

    pdf_bytes = build_progress_report_pdf(
        customer=customer,
        timeline_entries=timeline.entries,
        notes=notes,
        recommendations=payload.recommendations,
    )

    storage_key = f"customers/{customer_id}/reports/{uuid.uuid4()}.pdf"
    try:
        upload_bytes(object_key=storage_key, data=pdf_bytes, content_type="application/pdf")
        pdf_storage_key = storage_key
    except StorageNotConfiguredError:
        # Best-effort — the PDF is still returned to the caller either way;
        # only the "save for later re-download" feature degrades.
        pdf_storage_key = None

    report = Report(customer_id=customer_id, generated_by=user.id, pdf_storage_key=pdf_storage_key)
    report_repository.create_report(db, report=report)
    record_audit_event(
        db,
        actor_id=user.id,
        action="report.generate",
        entity_type="report",
        entity_id=str(report.id),
        metadata={"stored": pdf_storage_key is not None},
    )
    db.commit()

    return pdf_bytes


def list_reports(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> list[ReportRead]:
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    reports = report_repository.list_reports_for_customer(db, customer_id=customer_id)
    return [_to_read_model(report) for report in reports]


def _to_read_model(report: Report) -> ReportRead:
    download_url = None
    if report.pdf_storage_key:
        try:
            download_url = generate_presigned_get_url(
                object_key=report.pdf_storage_key, expires_in=PRESIGN_EXPIRES_IN
            )
        except StorageNotConfiguredError:
            download_url = None
    return ReportRead(
        id=report.id,
        customer_id=report.customer_id,
        generated_by=report.generated_by,
        created_at=report.created_at,
        download_url=download_url,
    )
