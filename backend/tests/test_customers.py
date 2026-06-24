import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.customer import Customer
from tests.conftest import login_as, make_user


def _create_customer_payload(**overrides) -> dict:
    payload = {"name": "Test Customer", "phone": "555-9999", "email": "test@example.test"}
    payload.update(overrides)
    return payload


def test_front_desk_can_create_customer(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post("/api/v1/customers", json=_create_customer_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Test Customer"
    assert body["status"] == "lead"


def test_stylist_cannot_create_customer(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.STYLIST)
    response = client.post("/api/v1/customers", json=_create_customer_payload())
    assert response.status_code == 403


def test_customer_role_cannot_create_customer(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.post("/api/v1/customers", json=_create_customer_payload())
    assert response.status_code == 403


def test_admin_sees_all_customers(client: TestClient, db_session: Session) -> None:
    db_session.add_all([Customer(name="Customer A"), Customer(name="Customer B")])
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.get("/api/v1/customers")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_stylist_sees_only_assigned_customers(client: TestClient, db_session: Session) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    assigned = Customer(name="Assigned Customer", assigned_stylist_id=stylist.id)
    other = Customer(name="Other Customer", assigned_stylist_id=other_stylist.id)
    db_session.add_all([assigned, other])
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.get("/api/v1/customers")
    assert response.status_code == 200
    names = [c["name"] for c in response.json()]
    assert names == ["Assigned Customer"]


def test_customer_sees_only_own_record(client: TestClient, db_session: Session) -> None:
    customer_user = make_user(db_session, role=Role.CUSTOMER)
    other_user = make_user(db_session, role=Role.CUSTOMER, name="Other Customer User")
    own = Customer(name="Self", user_id=customer_user.id)
    other = Customer(name="Someone Else", user_id=other_user.id)
    db_session.add_all([own, other])
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER, user_id=customer_user.id)
    response = client.get("/api/v1/customers")
    assert response.status_code == 200
    names = [c["name"] for c in response.json()]
    assert names == ["Self"]


def test_get_customer_not_found(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{uuid.uuid4()}")
    assert response.status_code == 404


def test_admin_can_update_customer_status(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Pipeline Customer", status="lead")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.patch(
        f"/api/v1/customers/{customer.id}", json={"status": "consultation_scheduled"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "consultation_scheduled"


def test_customer_cannot_update_customer(client: TestClient, db_session: Session) -> None:
    customer_user = make_user(db_session, role=Role.CUSTOMER)
    customer = Customer(name="Self", user_id=customer_user.id, status="lead")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER, user_id=customer_user.id)
    response = client.patch(f"/api/v1/customers/{customer.id}", json={"status": "active_customer"})
    assert response.status_code == 403
