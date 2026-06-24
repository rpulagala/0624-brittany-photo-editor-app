from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.appointment import Appointment
from app.models.customer import Customer
from app.models.message import Message
from tests.conftest import login_as, make_user


def test_customer_cannot_view_risk_flags(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.get("/api/v1/ai/risk-flags")
    assert response.status_code == 403


def test_customer_with_no_issues_not_flagged(client: TestClient, db_session: Session) -> None:
    db_session.add(Customer(name="Healthy Customer", status="active_customer"))
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    assert response.status_code == 200
    assert response.json()["customers"] == []


def test_overdue_unresolved_appointment_is_flagged(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Overdue Customer", status="active_customer")
    db_session.add(customer)
    db_session.flush()

    db_session.add(
        Appointment(
            customer_id=customer.id,
            type="follow_up",
            status="scheduled",
            scheduled_at=datetime.now(timezone.utc) - timedelta(days=3),
        )
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    body = response.json()["customers"]
    assert len(body) == 1
    assert body[0]["customer_id"] == str(customer.id)
    reasons = [flag["reason"] for flag in body[0]["flags"]]
    assert "overdue_appointment" in reasons


def test_resolved_past_appointment_not_flagged_as_overdue(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Resolved Customer", status="active_customer")
    db_session.add(customer)
    db_session.flush()

    db_session.add(
        Appointment(
            customer_id=customer.id,
            type="follow_up",
            status="completed",
            scheduled_at=datetime.now(timezone.utc) - timedelta(days=3),
        )
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    assert response.json()["customers"] == []


def test_outbound_message_with_no_inbound_reply_is_flagged(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Quiet Customer", status="active_customer", phone="555-1111")
    db_session.add(customer)
    db_session.flush()

    db_session.add(
        Message(
            customer_id=customer.id,
            channel="sms",
            direction="outbound",
            status="sent",
            content="Hi there",
            created_at=datetime.now(timezone.utc) - timedelta(days=5),
        )
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    body = response.json()["customers"]
    assert len(body) == 1
    reasons = [flag["reason"] for flag in body[0]["flags"]]
    assert "no_recent_contact" in reasons


def test_inbound_reply_after_outbound_suppresses_no_contact_flag(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Responsive Customer", status="active_customer", phone="555-2222")
    db_session.add(customer)
    db_session.flush()

    now = datetime.now(timezone.utc)
    db_session.add_all(
        [
            Message(
                customer_id=customer.id,
                channel="sms",
                direction="outbound",
                status="sent",
                content="Hi there",
                created_at=now - timedelta(days=5),
            ),
            Message(
                customer_id=customer.id,
                channel="sms",
                direction="inbound",
                status="delivered",
                content="Got it, thanks!",
                created_at=now - timedelta(days=4),
            ),
        ]
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    assert response.json()["customers"] == []


def test_stalled_lead_with_no_appointment_is_flagged(client: TestClient, db_session: Session) -> None:
    old_created_at = datetime.now(timezone.utc) - timedelta(days=20)
    customer = Customer(name="Stalled Lead", status="lead", created_at=old_created_at)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    body = response.json()["customers"]
    assert len(body) == 1
    reasons = [flag["reason"] for flag in body[0]["flags"]]
    assert "stalled_lead" in reasons


def test_recent_lead_not_flagged_as_stalled(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Fresh Lead", status="lead")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    assert response.json()["customers"] == []


def test_stalled_lead_with_upcoming_appointment_not_flagged(
    client: TestClient, db_session: Session
) -> None:
    old_created_at = datetime.now(timezone.utc) - timedelta(days=20)
    customer = Customer(name="Lead With Appointment", status="lead", created_at=old_created_at)
    db_session.add(customer)
    db_session.flush()

    db_session.add(
        Appointment(
            customer_id=customer.id,
            type="consultation",
            status="scheduled",
            scheduled_at=datetime.now(timezone.utc) + timedelta(days=2),
        )
    )
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/ai/risk-flags")
    assert response.json()["customers"] == []


def test_stylist_only_sees_risk_flags_for_assigned_customers(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")

    old_created_at = datetime.now(timezone.utc) - timedelta(days=20)
    mine = Customer(name="My Stalled Lead", status="lead", created_at=old_created_at, assigned_stylist_id=stylist.id)
    not_mine = Customer(
        name="Their Stalled Lead", status="lead", created_at=old_created_at, assigned_stylist_id=other_stylist.id
    )
    db_session.add_all([mine, not_mine])
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.get("/api/v1/ai/risk-flags")
    body = response.json()["customers"]
    assert len(body) == 1
    assert body[0]["customer_id"] == str(mine.id)
