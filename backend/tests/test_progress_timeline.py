import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.appointment import Appointment
from app.models.customer import Customer
from app.models.photo import Photo
from tests.conftest import login_as, make_user


def test_timeline_for_missing_customer_returns_404(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{uuid.uuid4()}/progress-timeline")
    assert response.status_code == 404


def test_customer_cannot_view_other_customers_timeline(client: TestClient, db_session: Session) -> None:
    other_customer = Customer(name="Not Mine")
    db_session.add(other_customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.get(f"/api/v1/customers/{other_customer.id}/progress-timeline")
    assert response.status_code == 404


def test_stylist_cannot_view_unassigned_customer_timeline(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    customer = Customer(name="Not Mine", assigned_stylist_id=other_stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.get(f"/api/v1/customers/{customer.id}/progress-timeline")
    assert response.status_code == 404


def test_customer_can_view_own_timeline(client: TestClient, db_session: Session) -> None:
    customer_user = make_user(db_session, role=Role.CUSTOMER)
    customer = Customer(name="Self", user_id=customer_user.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER, user_id=customer_user.id)
    response = client.get(f"/api/v1/customers/{customer.id}/progress-timeline")
    assert response.status_code == 200
    assert response.json()["entries"] == []


def test_timeline_merges_and_sorts_photos_and_appointments_chronologically(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Timeline Customer")
    db_session.add(customer)
    db_session.flush()

    admin = make_user(db_session, role=Role.ADMIN)
    base = datetime.now(timezone.utc).replace(microsecond=0)

    # Deliberately inserted out of chronological order.
    db_session.add_all(
        [
            Appointment(
                customer_id=customer.id,
                type="hair_restoration_session",
                status="completed",
                scheduled_at=base + timedelta(days=10),
            ),
            Photo(
                customer_id=customer.id,
                category="before",
                subtype="front",
                storage_key=f"customers/{customer.id}/before/front.jpg",
                uploaded_by=admin.id,
                upload_date=base,
            ),
            Photo(
                customer_id=customer.id,
                category="result",
                subtype="month_1",
                storage_key=f"customers/{customer.id}/result/month_1.jpg",
                uploaded_by=admin.id,
                upload_date=base + timedelta(days=40),
            ),
            Appointment(
                customer_id=customer.id,
                type="consultation",
                status="completed",
                scheduled_at=base - timedelta(days=5),
            ),
        ]
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{customer.id}/progress-timeline")
    assert response.status_code == 200
    body = response.json()
    assert body["customer_id"] == str(customer.id)

    entries = body["entries"]
    assert len(entries) == 4

    occurred_ats = [entry["occurred_at"] for entry in entries]
    assert occurred_ats == sorted(occurred_ats)

    assert entries[0]["entry_type"] == "appointment"
    assert entries[0]["appointment"]["type"] == "consultation"

    assert entries[1]["entry_type"] == "photo"
    assert entries[1]["photo"]["category"] == "before"

    assert entries[2]["entry_type"] == "appointment"
    assert entries[2]["appointment"]["type"] == "hair_restoration_session"

    assert entries[3]["entry_type"] == "photo"
    assert entries[3]["photo"]["category"] == "result"


def test_timeline_includes_all_appointment_statuses(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Status Customer")
    db_session.add(customer)
    db_session.flush()

    base = datetime.now(timezone.utc)
    db_session.add_all(
        [
            Appointment(customer_id=customer.id, type="consultation", status="scheduled", scheduled_at=base),
            Appointment(
                customer_id=customer.id, type="follow_up", status="no_show", scheduled_at=base + timedelta(days=1)
            ),
        ]
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{customer.id}/progress-timeline")
    entries = response.json()["entries"]
    statuses = {entry["appointment"]["status"] for entry in entries}
    assert statuses == {"scheduled", "no_show"}
