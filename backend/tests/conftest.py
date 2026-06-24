"""Test fixtures.

Auth provider verification (Clerk/Auth0) isn't wired up yet — see
app/core/security.py. Until it is, integration tests exercise real RBAC
and persistence behavior by overriding `get_current_user` directly with
FastAPI's dependency_overrides, which is the standard way to test behind
an auth dependency without a live provider.
"""

import uuid
from collections.abc import Generator

import pytest
import sqlalchemy
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.security import CurrentUser, Role, get_current_user
from app.main import app
from app.models.user import User

TEST_DB_NAME = "hair_platform_test"


def _swap_db_name(url: str, db_name: str) -> str:
    base, _, _ = url.rpartition("/")
    return f"{base}/{db_name}"


@pytest.fixture(scope="session")
def test_engine() -> Generator[sqlalchemy.Engine, None, None]:
    settings = get_settings()
    maintenance_url = _swap_db_name(settings.database_url, "postgres")
    test_url = _swap_db_name(settings.database_url, TEST_DB_NAME)

    maintenance_engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT")
    with maintenance_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB_NAME}
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    maintenance_engine.dispose()

    engine = create_engine(test_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: sqlalchemy.Engine) -> Generator[Session, None, None]:
    """Wrap each test in an outer transaction + SAVEPOINT so that the
    service layer's own `db.commit()` calls land on the SAVEPOINT instead
    of ending the outer transaction — see SQLAlchemy's "Joining a Session
    into an External Transaction" pattern. Everything is rolled back at
    the end regardless of what the code under test committed."""
    connection = test_engine.connect()
    outer_transaction = connection.begin()
    session = sessionmaker(bind=connection)()
    session.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def restart_savepoint(session: Session, transaction) -> None:
        if transaction.nested and not transaction._parent.nested:
            session.begin_nested()

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)


def make_user(db_session: Session, *, role: Role, name: str = "Test User") -> User:
    """Insert a real `users` row so tests can satisfy FK constraints
    (assigned_stylist_id, user_id, audit_logs.actor_id, etc.)."""
    user = User(role=role, name=name, email=f"{uuid.uuid4()}@clinic.test")
    db_session.add(user)
    db_session.flush()
    return user


def login_as(
    client: TestClient, db_session: Session, *, role: Role, user_id: uuid.UUID | None = None
) -> CurrentUser:
    """Override the auth dependency for the lifetime of `client` so requests
    act as the given role/identity, without needing a live auth provider.

    If `user_id` isn't supplied, a backing `users` row is created so that
    any audit_logs.actor_id FK written during the request resolves —
    pass an existing user's id (e.g. from `make_user`) to act as a
    specific, already-created identity instead."""
    if user_id is None:
        user_id = make_user(db_session, role=role).id
    current_user = CurrentUser(id=user_id, role=role, email=f"{role.value}@clinic.test")
    client.app.dependency_overrides[get_current_user] = lambda: current_user
    return current_user
