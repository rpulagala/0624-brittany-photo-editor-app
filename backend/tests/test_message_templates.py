import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import Role
from app.models.message import MessageTemplate
from tests.conftest import login_as


def test_admin_can_create_template(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.post(
        "/api/v1/message-templates",
        json={
            "name": "Appointment Reminder",
            "channel": "sms",
            "body": "Hi {{customer_name}}, reminder for your appointment.",
        },
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Appointment Reminder"


def test_stylist_cannot_create_template(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.STYLIST)
    response = client.post(
        "/api/v1/message-templates",
        json={"name": "Test", "channel": "sms", "body": "Hi {{customer_name}}"},
    )
    assert response.status_code == 403


def test_customer_cannot_list_templates(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.CUSTOMER)
    response = client.get("/api/v1/message-templates")
    assert response.status_code == 403


def test_stylist_can_list_templates(client: TestClient, db_session: Session) -> None:
    db_session.add(MessageTemplate(name="Reminder", channel="sms", body="Hi {{customer_name}}"))
    db_session.commit()

    login_as(client, db_session, role=Role.STYLIST)
    response = client.get("/api/v1/message-templates")
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_admin_can_update_template(client: TestClient, db_session: Session) -> None:
    template = MessageTemplate(name="Reminder", channel="sms", body="Old body")
    db_session.add(template)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.patch(
        f"/api/v1/message-templates/{template.id}", json={"body": "New body {{customer_name}}"}
    )
    assert response.status_code == 200
    assert response.json()["body"] == "New body {{customer_name}}"


def test_front_desk_cannot_update_template(client: TestClient, db_session: Session) -> None:
    template = MessageTemplate(name="Reminder", channel="sms", body="Body")
    db_session.add(template)
    db_session.commit()

    login_as(client, db_session, role=Role.FRONT_DESK)
    response = client.patch(f"/api/v1/message-templates/{template.id}", json={"body": "New"})
    assert response.status_code == 403


def test_admin_can_delete_template(client: TestClient, db_session: Session) -> None:
    template = MessageTemplate(name="Reminder", channel="sms", body="Body")
    db_session.add(template)
    db_session.commit()

    login_as(client, db_session, role=Role.ADMIN)
    response = client.delete(f"/api/v1/message-templates/{template.id}")
    assert response.status_code == 204
    assert client.get(f"/api/v1/message-templates/{template.id}").status_code == 404


def test_get_missing_template_returns_404(client: TestClient, db_session: Session) -> None:
    login_as(client, db_session, role=Role.ADMIN)
    response = client.get(f"/api/v1/message-templates/{uuid.uuid4()}")
    assert response.status_code == 404
