import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.appointment import Appointment
from app.models.customer import Customer
from tests.conftest import login_as, make_user


def test_front_desk_can_create_appointment(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Appointment Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post(
        "/api/v1/appointments",
        json={
            "customer_id": str(customer.id),
            "type": "consultation",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
            "duration_minutes": 45,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "scheduled"
    assert body["type"] == "consultation"


def test_customer_cannot_create_appointment(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Appointment Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.post(
        "/api/v1/appointments",
        json={
            "customer_id": str(customer.id),
            "type": "consultation",
            "scheduled_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert response.status_code == 403


def test_stylist_sees_only_own_appointments(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Shared Customer")
    db_session.add(customer)
    db_session.flush()

    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    mine = Appointment(
        customer_id=customer.id,
        stylist_id=stylist.id,
        type="consultation",
        scheduled_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    not_mine = Appointment(
        customer_id=customer.id,
        stylist_id=other_stylist.id,
        type="follow_up",
        scheduled_at=datetime.now(timezone.utc) + timedelta(days=2),
    )
    db_session.add_all([mine, not_mine])
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.get("/api/v1/appointments")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["type"] == "consultation"


def test_update_appointment_status(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Status Customer")
    db_session.add(customer)
    db_session.flush()

    appointment = Appointment(
        customer_id=customer.id, type="consultation", scheduled_at=datetime.now(timezone.utc)
    )
    db_session.add(appointment)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.patch(
        f"/api/v1/appointments/{appointment.id}/status", json={"status": "completed"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_update_status_for_missing_appointment_returns_404(
    client: TestClient, db_session: Session
) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.patch(
        f"/api/v1/appointments/{uuid.uuid4()}/status", json={"status": "completed"}
    )
    assert response.status_code == 404
