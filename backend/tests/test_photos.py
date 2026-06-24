import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.customer import Customer
from tests.conftest import login_as, make_user


def test_presign_fails_with_503_when_storage_not_configured(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Photo Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos/presign",
        json={"category": "before", "subtype": "front", "content_type": "image/jpeg"},
    )
    assert response.status_code == 503


def test_customer_can_confirm_own_before_photo(client: TestClient, db_session: Session) -> None:
    customer_user = make_user(db_session, role=Role.CUSTOMER)
    customer = Customer(name="Self", user_id=customer_user.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER, user_id=customer_user.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/before/test.jpg",
            "category": "before",
            "subtype": "front",
            "notes": "Initial photo",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["category"] == "before"
    assert body["subtype"] == "front"
    assert body["view_url"] is None  # storage not configured — degrades gracefully


def test_customer_cannot_confirm_simulation_photo(client: TestClient, db_session: Session) -> None:
    customer_user = make_user(db_session, role=Role.CUSTOMER)
    customer = Customer(name="Self", user_id=customer_user.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER, user_id=customer_user.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/simulation/test.jpg",
            "category": "simulation",
            "subtype": "moderate",
        },
    )
    assert response.status_code == 403


def test_stylist_can_confirm_simulation_for_assigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    customer = Customer(name="Assigned Customer", assigned_stylist_id=stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/simulation/test.jpg",
            "category": "simulation",
            "subtype": "moderate",
        },
    )
    assert response.status_code == 201


def test_stylist_cannot_confirm_photo_for_unassigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    customer = Customer(name="Not Mine", assigned_stylist_id=other_stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/simulation/test.jpg",
            "category": "simulation",
            "subtype": "moderate",
        },
    )
    assert response.status_code == 404


def test_front_desk_cannot_confirm_simulation_photo(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Front Desk Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/simulation/test.jpg",
            "category": "simulation",
            "subtype": "moderate",
        },
    )
    assert response.status_code == 403


def test_confirm_rejects_invalid_subtype(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Bad Subtype Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/before/test.jpg",
            "category": "before",
            "subtype": "not_a_real_subtype",
        },
    )
    assert response.status_code == 400


def test_confirm_rejects_storage_key_for_different_customer(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Real Customer")
    db_session.add(customer)
    db_session.commit()
    other_customer_id = uuid.uuid4()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{other_customer_id}/before/test.jpg",
            "category": "before",
            "subtype": "front",
        },
    )
    assert response.status_code == 400


def test_list_photos_returns_uploaded_photo(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Gallery Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    client.post(
        f"/api/v1/customers/{customer.id}/photos",
        json={
            "storage_key": f"customers/{customer.id}/before/test.jpg",
            "category": "before",
            "subtype": "crown",
        },
    )

    response = client.get(f"/api/v1/customers/{customer.id}/photos")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["subtype"] == "crown"


def test_list_photos_for_missing_customer_returns_404(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/customers/{uuid.uuid4()}/photos")
    assert response.status_code == 404
