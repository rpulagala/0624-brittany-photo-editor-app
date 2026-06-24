import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_role
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate
from app.services import customer_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerRead])
def list_customers(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[CustomerRead]:
    return customer_service.list_customers(db, user=user)


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_role(Role.ADMIN, Role.FRONT_DESK)),
) -> CustomerRead:
    return customer_service.create_customer(db, user=user, payload=payload)


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> CustomerRead:
    customer = customer_service.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_role(Role.ADMIN, Role.FRONT_DESK, Role.STYLIST)),
) -> CustomerRead:
    customer = customer_service.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer_service.update_customer(db, user=user, customer=customer, payload=payload)
