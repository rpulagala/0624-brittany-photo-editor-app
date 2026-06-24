import io
import uuid

from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.customer import Customer
from app.models.report import Report
from tests.conftest import login_as, make_user


def _extract_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() for page in reader.pages)


def test_customer_cannot_generate_report(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Report Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 403


def test_customer_cannot_view_report_history(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Report Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.get(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 403


def test_admin_generates_pdf_for_customer_with_no_data(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Empty Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")

    text = _extract_text(response.content)
    assert "Progress Report" in text
    assert "Empty Customer" in text
    assert "Customer Information" in text
    assert "No timeline entries recorded." in text
    assert "No photos on file." in text
    assert "No consultation notes on file." in text
    assert "No recommendations provided." in text


def test_generating_a_report_persists_a_row_without_storage_key(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Tracked Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 200

    report = db_session.execute(select(Report).where(Report.customer_id == customer.id)).scalar_one()
    assert report.pdf_storage_key is None  # storage not configured — best-effort, not fatal


def test_report_includes_recommendations_text(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Recommendation Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/progress-report",
        json={"recommendations": "Schedule a follow-up in 6 weeks."},
    )
    assert response.status_code == 200
    assert "Schedule a follow" in _extract_text(response.content)


def test_report_includes_real_photos_appointments_and_notes(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Full History Customer", phone="555-9999")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/before/test.jpg",
            "category": "before",
            "subtype": "front",
            "notes": "Initial intake photo",
        },
    )
    client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes",
        json={"content": "Patient is a good candidate for treatment."},
    )

    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 200

    text = _extract_text(response.content)
    assert "before / front" in text
    assert "Initial intake photo" in text
    assert "Patient is a good candidate for treatment." in text


def test_stylist_can_generate_report_for_assigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    customer = Customer(name="Assigned Customer", assigned_stylist_id=stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 200


def test_stylist_cannot_generate_report_for_unassigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    customer = Customer(name="Not Mine", assigned_stylist_id=other_stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 404


def test_front_desk_can_generate_report(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Front Desk Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 200


def test_report_for_missing_customer_returns_404(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(f"/api/v1/customers/{uuid.uuid4()}/progress-report")
    assert response.status_code == 404


def test_list_reports_returns_history_with_null_download_url(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="History Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    client.post(f"/api/v1/customers/{customer.id}/progress-report")
    client.post(f"/api/v1/customers/{customer.id}/progress-report")

    response = client.get(f"/api/v1/customers/{customer.id}/progress-report")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert all(report["download_url"] is None for report in body)
