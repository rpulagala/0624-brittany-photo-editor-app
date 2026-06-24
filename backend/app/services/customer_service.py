import uuid

from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser
from app.models.customer import Customer
from app.repositories import customer_repository
from app.schemas.customer import CustomerCreate, CustomerUpdate


def list_customers(db: Session, *, user: CurrentUser) -> list[Customer]:
    return customer_repository.list_customers(db, user=user)


def get_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer | None:
    return customer_repository.get_customer(db, user=user, customer_id=customer_id)


def create_customer(db: Session, *, user: CurrentUser, payload: CustomerCreate) -> Customer:
    customer = Customer(**payload.model_dump(), created_by=user.id)
    customer_repository.create_customer(db, customer=customer)
    record_audit_event(
        db,
        actor_id=user.id,
        action="customer.create",
        entity_type="customer",
        entity_id=str(customer.id),
    )
    db.commit()
    return customer


def update_customer(
    db: Session, *, user: CurrentUser, customer: Customer, payload: CustomerUpdate
) -> Customer:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)
    record_audit_event(
        db,
        actor_id=user.id,
        action="customer.update",
        entity_type="customer",
        entity_id=str(customer.id),
        metadata=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    return customer
