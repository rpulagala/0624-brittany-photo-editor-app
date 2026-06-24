from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.appointment import Appointment
from app.models.customer import Customer
from tests.conftest import login_as


def test_stylist_cannot_view_dashboard(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.STYLIST)
    response = client.get("/api/v1/dashboard/metrics")
    assert response.status_code == 403


def test_front_desk_cannot_view_dashboard(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.get("/api/v1/dashboard/metrics")
    assert response.status_code == 403


def test_admin_can_view_dashboard_with_default_range(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/dashboard/metrics")
    assert response.status_code == 200
    body = response.json()
    assert "customers" in body
    assert "appointments" in body


def test_new_leads_counts_customers_created_in_range(client: TestClient, db_session: Session) -> None:
    db_session.add_all([Customer(name="Lead One"), Customer(name="Lead Two")])
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    now = datetime.now(timezone.utc)
    response = client.get(
        "/api/v1/dashboard/metrics",
        params={
            "start": (now - timedelta(minutes=5)).isoformat(),
            "end": (now + timedelta(minutes=5)).isoformat(),
        },
    )
    assert response.status_code == 200
    assert response.json()["customers"]["new_leads"] == 2


def test_new_leads_excludes_customers_outside_range(client: TestClient, db_session: Session) -> None:
    db_session.add(Customer(name="Old Lead"))
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    far_past = datetime(2000, 1, 1, tzinfo=timezone.utc)
    response = client.get(
        "/api/v1/dashboard/metrics",
        params={"start": far_past.isoformat(), "end": (far_past + timedelta(days=1)).isoformat()},
    )
    assert response.status_code == 200
    assert response.json()["customers"]["new_leads"] == 0


def test_active_and_returning_customer_counts(client: TestClient, db_session: Session) -> None:
    db_session.add_all(
        [
            Customer(name="Active One", status="active_customer"),
            Customer(name="Active Two", status="active_customer"),
            Customer(name="Maintenance One", status="maintenance_customer"),
            Customer(name="Lead", status="lead"),
        ]
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/dashboard/metrics")
    body = response.json()
    assert body["customers"]["active_customers"] == 2
    assert body["customers"]["returning_customers"] == 1


def test_conversions_counts_status_change_to_consultation_scheduled(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Convertible Lead", status="lead")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    update_response = client.patch(
        f"/api/v1/customers/{customer.id}", json={"status": "consultation_scheduled"}
    )
    assert update_response.status_code == 200

    now = datetime.now(timezone.utc)
    response = client.get(
        "/api/v1/dashboard/metrics",
        params={
            "start": (now - timedelta(minutes=5)).isoformat(),
            "end": (now + timedelta(minutes=5)).isoformat(),
        },
    )
    assert response.json()["customers"]["conversions"] == 1


def test_conversion_to_other_status_not_counted(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Skips Consultation", status="lead")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    client.patch(f"/api/v1/customers/{customer.id}", json={"status": "active_customer"})

    response = client.get("/api/v1/dashboard/metrics")
    assert response.json()["customers"]["conversions"] == 0


def test_appointment_metrics_counts_and_no_show_rate(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Appt Customer")
    db_session.add(customer)
    db_session.flush()

    base = datetime.now(timezone.utc)
    db_session.add_all(
        [
            Appointment(customer_id=customer.id, type="consultation", status="completed", scheduled_at=base),
            Appointment(customer_id=customer.id, type="consultation", status="completed", scheduled_at=base),
            Appointment(customer_id=customer.id, type="consultation", status="no_show", scheduled_at=base),
            Appointment(customer_id=customer.id, type="consultation", status="cancelled", scheduled_at=base),
            Appointment(customer_id=customer.id, type="consultation", status="scheduled", scheduled_at=base),
        ]
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(
        "/api/v1/dashboard/metrics",
        params={
            "start": (base - timedelta(minutes=1)).isoformat(),
            "end": (base + timedelta(minutes=1)).isoformat(),
        },
    )
    body = response.json()["appointments"]
    assert body["appointments_scheduled"] == 5
    assert body["appointments_completed"] == 2
    # 1 no-show out of 4 resolved outcomes (2 completed + 1 no_show + 1 cancelled) = 25%
    assert body["no_show_rate"] == 25.0


def test_no_show_rate_is_zero_with_no_resolved_appointments(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Appt Customer")
    db_session.add(customer)
    db_session.flush()

    base = datetime.now(timezone.utc)
    db_session.add(
        Appointment(customer_id=customer.id, type="consultation", status="scheduled", scheduled_at=base)
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(
        "/api/v1/dashboard/metrics",
        params={
            "start": (base - timedelta(minutes=1)).isoformat(),
            "end": (base + timedelta(minutes=1)).isoformat(),
        },
    )
    assert response.json()["appointments"]["no_show_rate"] == 0.0
