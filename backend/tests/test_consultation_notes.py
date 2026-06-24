import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.appointment import Appointment
from app.models.customer import Customer
from tests.conftest import login_as, make_user


def test_customer_cannot_view_own_consultation_notes(client: TestClient, db_session: Session) -> None:
    customer_user = make_user(db_session, role=Role.CUSTOMER)
    customer = Customer(name="Self", user_id=customer_user.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER, user_id=customer_user.id)
    response = client.get(f"/api/v1/customers/{customer.id}/consultation-notes")
    assert response.status_code == 403


def test_customer_cannot_create_consultation_note(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Self")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes", json={"content": "Hello"}
    )
    assert response.status_code == 403


def test_front_desk_can_view_but_not_create_notes(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Front Desk Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    list_response = client.get(f"/api/v1/customers/{customer.id}/consultation-notes")
    assert list_response.status_code == 200

    create_response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes", json={"content": "Hello"}
    )
    assert create_response.status_code == 403


def test_stylist_can_create_note_for_assigned_customer(client: TestClient, db_session: Session) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    customer = Customer(name="Assigned Customer", assigned_stylist_id=stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes",
        json={"content": "Discussed Norwood III treatment options."},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["content"] == "Discussed Norwood III treatment options."
    assert body["author_id"] == str(stylist.id)


def test_stylist_cannot_create_note_for_unassigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    customer = Customer(name="Not Mine", assigned_stylist_id=other_stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes", json={"content": "Hello"}
    )
    assert response.status_code == 404


def test_admin_can_create_note_for_any_customer(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Any Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes", json={"content": "Admin note"}
    )
    assert response.status_code == 201


def test_list_notes_returns_most_recent_first(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="History Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    client.post(f"/api/v1/customers/{customer.id}/consultation-notes", json={"content": "First note"})
    client.post(f"/api/v1/customers/{customer.id}/consultation-notes", json={"content": "Second note"})

    response = client.get(f"/api/v1/customers/{customer.id}/consultation-notes")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["content"] == "Second note"
    assert body[1]["content"] == "First note"


def test_note_can_reference_a_valid_appointment(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Appointment Customer")
    db_session.add(customer)
    db_session.flush()
    appointment = Appointment(
        customer_id=customer.id, type="consultation", scheduled_at=datetime.now(timezone.utc)
    )
    db_session.add(appointment)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes",
        json={"content": "Notes from today's consultation", "appointment_id": str(appointment.id)},
    )
    assert response.status_code == 201
    assert response.json()["appointment_id"] == str(appointment.id)


def test_note_rejects_appointment_from_different_customer(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Customer A")
    other_customer = Customer(name="Customer B")
    db_session.add_all([customer, other_customer])
    db_session.flush()
    other_appointment = Appointment(
        customer_id=other_customer.id, type="consultation", scheduled_at=datetime.now(timezone.utc)
    )
    db_session.add(other_appointment)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/consultation-notes",
        json={"content": "Mismatched note", "appointment_id": str(other_appointment.id)},
    )
    assert response.status_code == 400


def test_note_for_missing_customer_returns_404(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{uuid.uuid4()}/consultation-notes")
    assert response.status_code == 404
