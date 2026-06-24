import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.ai_output import AiOutput
from app.models.customer import Customer
from app.services import message_generation_service
from tests.conftest import login_as, make_user


def test_admin_draft_request_fails_with_503_when_ai_not_configured(
    client: TestClient, db_session: Session
) -> None:
    customer = Customer(name="Draft Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(customer.id), "channel": "sms", "purpose": "appointment_reminder"},
    )
    assert response.status_code == 503

    # No AiOutput should be persisted for a generation that never produced a draft.
    assert db_session.execute(select(AiOutput)).first() is None


def test_front_desk_cannot_generate_draft(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Draft Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(customer.id), "channel": "sms", "purpose": "general"},
    )
    assert response.status_code == 403


def test_customer_cannot_generate_draft(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Draft Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(customer.id), "channel": "sms", "purpose": "general"},
    )
    assert response.status_code == 403


def test_stylist_can_request_draft_for_assigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    customer = Customer(name="Assigned Customer", assigned_stylist_id=stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(customer.id), "channel": "email", "purpose": "follow_up"},
    )
    # RBAC + scoping passed; fails only because AI isn't configured.
    assert response.status_code == 503


def test_stylist_cannot_request_draft_for_unassigned_customer(
    client: TestClient, db_session: Session
) -> None:
    stylist = make_user(db_session, role=Role.STYLIST)
    other_stylist = make_user(db_session, role=Role.STYLIST, name="Other Stylist")
    customer = Customer(name="Not Mine", assigned_stylist_id=other_stylist.id)
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST, user_id=stylist.id)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(customer.id), "channel": "sms", "purpose": "general"},
    )
    assert response.status_code == 404


def test_draft_for_missing_customer_returns_404(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(uuid.uuid4()), "channel": "sms", "purpose": "general"},
    )
    assert response.status_code == 404


def test_successful_draft_is_persisted_and_returned(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exercises the success path by faking the Anthropic call — verifies
    the response shape and that the draft is logged to ai_outputs for
    traceability, without depending on a real API key."""
    monkeypatch.setattr(
        message_generation_service, "generate_text", lambda **kwargs: "Hi! Just a reminder about your visit."
    )

    customer = Customer(name="Draft Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={
            "customer_id": str(customer.id),
            "channel": "sms",
            "purpose": "appointment_reminder",
            "instructions": "Keep it brief",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["draft"] == "Hi! Just a reminder about your visit."
    assert body["customer_id"] == str(customer.id)
    assert body["channel"] == "sms"

    output = db_session.execute(select(AiOutput)).scalar_one()
    assert output.type == "message_draft"
    assert output.output == "Hi! Just a reminder about your visit."
    assert output.customer_id == customer.id


def test_draft_rejects_invalid_purpose(client: TestClient, db_session: Session) -> None:
    customer = Customer(name="Draft Customer")
    db_session.add(customer)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        "/api/v1/ai/message-draft",
        json={"customer_id": str(customer.id), "channel": "sms", "purpose": "not_a_real_purpose"},
    )
    assert response.status_code == 422
