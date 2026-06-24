import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, Role
from app.models.customer import Customer


def list_customers(db: Session, *, user: CurrentUser) -> list[Customer]:
    """Role-scoped listing — enforced here, not just at the API layer, so
    every call site gets the same privacy guarantee regardless of route."""
    stmt = select(Customer)
    if user.role == Role.STYLIST:
        stmt = stmt.where(Customer.assigned_stylist_id == user.id)
    elif user.role == Role.CUSTOMER:
        stmt = stmt.where(Customer.user_id == user.id)
    return list(db.execute(stmt).scalars())


def get_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer | None:
    customer = db.get(Customer, customer_id)
    if customer is None:
        return None
    if user.role == Role.STYLIST and customer.assigned_stylist_id != user.id:
        return None
    if user.role == Role.CUSTOMER and customer.user_id != user.id:
        return None
    return customer


def create_customer(db: Session, *, customer: Customer) -> Customer:
    db.add(customer)
    db.flush()
    return customer
