"""Builds the Progress Report PDF (project-spec.txt Module 5: Customer
Information, Timeline, Photos, Notes, Recommendations).

Uses reportlab rather than the WeasyPrint suggestion in project-plan.md
section 9 — WeasyPrint needs native Cairo/Pango/GDK-Pixbuf libraries that
are unreliable to install (especially on Windows), while reportlab is
pure Python with zero system dependencies.

Photos are listed by metadata rather than embedded as images: embedding
would require fetching the actual binary from S3/R2 via the presigned URL,
which doesn't exist when storage isn't configured (project-plan.md section
13) — same limitation as everywhere else photos are referenced.
"""

import io
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.consultation_note import ConsultationNote
from app.models.customer import Customer
from app.schemas.progress_timeline import TimelineAppointmentEntry, TimelinePhotoEntry


def _format_date(value: datetime) -> str:
    return value.strftime("%b %d, %Y")


def build_progress_report_pdf(
    *,
    customer: Customer,
    timeline_entries: list[TimelinePhotoEntry | TimelineAppointmentEntry],
    notes: list[ConsultationNote],
    recommendations: str | None,
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.75 * inch, bottomMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"Progress Report — {customer.name}", styles["Title"]))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Customer Information", styles["Heading2"]))
    info_rows = [
        ["Status", customer.status.replace("_", " ").title()],
        ["Hair Loss Stage", customer.hair_loss_stage or "—"],
        ["Treatment Interest", customer.treatment_interest or "—"],
        ["Phone", customer.phone or "—"],
        ["Email", customer.email or "—"],
    ]
    table = Table(info_rows, colWidths=[150, 350])
    table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Timeline", styles["Heading2"]))
    if not timeline_entries:
        elements.append(Paragraph("No timeline entries recorded.", styles["BodyText"]))
    for entry in timeline_entries:
        if isinstance(entry, TimelinePhotoEntry):
            text = (
                f"{_format_date(entry.occurred_at)} — Photo: {entry.photo.category} / "
                f"{entry.photo.subtype.replace('_', ' ')}"
            )
        else:
            text = (
                f"{_format_date(entry.occurred_at)} — Appointment: "
                f"{entry.appointment.type.replace('_', ' ')} ({entry.appointment.status})"
            )
        elements.append(Paragraph(text, styles["BodyText"]))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Photos", styles["Heading2"]))
    photo_entries = [entry.photo for entry in timeline_entries if isinstance(entry, TimelinePhotoEntry)]
    if not photo_entries:
        elements.append(Paragraph("No photos on file.", styles["BodyText"]))
    for photo in photo_entries:
        text = f"{_format_date(photo.upload_date)} — {photo.category} / {photo.subtype.replace('_', ' ')}"
        if photo.notes:
            text += f" — {photo.notes}"
        elements.append(Paragraph(text, styles["BodyText"]))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Consultation Notes", styles["Heading2"]))
    if not notes:
        elements.append(Paragraph("No consultation notes on file.", styles["BodyText"]))
    for note in notes:
        elements.append(Paragraph(f"{_format_date(note.created_at)}: {note.content}", styles["BodyText"]))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Recommendations", styles["Heading2"]))
    elements.append(Paragraph(recommendations or "No recommendations provided.", styles["BodyText"]))

    doc.build(elements)
    return buffer.getvalue()
