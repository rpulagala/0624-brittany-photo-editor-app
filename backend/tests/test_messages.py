import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.customer import Customer
from app.models.message import MessageTemplate
from tests.conftest import login_as, make_user


def test_send_sms_fails_with_503_when_twilio_not_configured(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Has Phone", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "content": "Hello there"},
    )
    assert response.status_code == 503

    # The attempt is still recorded as a failed message for the audit/history trail.
    history = client.get(f"/api/v1/customers/{customer.id}/messages")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["status"] == "failed"


def test_front_desk_cannot_send_message(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Has Phone", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "content": "Hello there"},
    )
    assert response.status_code == 403


def test_customer_cannot_send_message(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Has Phone", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "content": "Hello there"},
    )
    assert response.status_code == 403


def test_stylist_can_send_to_assigned_customer(client: TestClient, db_session: Session) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    customer = Customer(name="Assigned", phone="555-1234", assigned_stylist_id=stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "content": "Hello there"},
    )
    assert response.status_code == 503  # Twilio not configured, but RBAC passed


def test_stylist_cannot_send_to_unassigned_customer(client: TestClient, db_session: Session) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    customer = Customer(name="Not Mine", phone="555-1234", assigned_stylist_id=other_stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "content": "Hello there"},
    )
    assert response.status_code == 404


def test_send_sms_rejected_without_phone_on_file(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="No Phone")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "content": "Hello there"},
    )
    assert response.status_code == 400


def test_send_email_rejected_without_email_on_file(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="No Email")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "email", "content": "Hello there"},
    )
    assert response.status_code == 400


def test_whatsapp_not_available_yet(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Customer", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "whatsapp", "content": "Hello there"},
    )
    assert response.status_code == 400


def test_template_renders_customer_name_into_content(client: TestClient, db_session: Session) -> None:
    template = MessageTemplate(
        name="Reminder", channel="sms", body="Hi {{customer_name}}, see you soon!"
    )
    db_session.add(template)
    customer = Customer(name="Jordan Park", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "template_id": str(template.id)},
    )
    assert response.status_code == 503  # provider not configured, but content was rendered

    history = client.get(f"/api/v1/customers/{customer.id}/messages").json()
    assert history[0]["content"] == "Hi Jordan Park, see you soon!"


def test_template_channel_mismatch_rejected(client: TestClient, db_session: Session) -> None:
    template = MessageTemplate(name="Email Template", channel="email", body="Hello {{customer_name}}")
    db_session.add(template)
    customer = Customer(name="Customer", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages",
        json={"channel": "sms", "template_id": str(template.id)},
    )
    assert response.status_code == 400


def test_send_requires_template_or_content(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Customer", phone="555-1234")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/messages", json={"channel": "sms"}
    )
    assert response.status_code == 422


def test_list_messages_for_missing_customer_returns_404(
    client: TestClient, db_session: Session
) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{uuid.uuid4()}/messages")
    assert response.status_code == 404
