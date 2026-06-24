import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.photo import PhotoConfirm, PhotoRead, PresignedUploadResponse, PhotoUploadRequest
from app.services import photo_service

router = APIRouter(prefix="/customers/{customer_id}/photos", tags=["photos"])


@router.post("/presign", response_model=PresignedUploadResponse)
def presign_photo_upload(
    customer_id: uuid.UUID,
    payload: PhotoUploadRequest,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> PresignedUploadResponse:
    result = photo_service.request_upload(db, user=user, customer_id=customer_id, payload=payload)
    return PresignedUploadResponse(**result)


@router.post("", response_model=PhotoRead, status_code=status.HTTP_201_CREATED)
def confirm_photo_upload(
    customer_id: uuid.UUID,
    payload: PhotoConfirm,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> PhotoRead:
    return photo_service.confirm_upload(db, user=user, customer_id=customer_id, payload=payload)


@router.get("", response_model=list[PhotoRead])
def list_customer_photos(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[PhotoRead]:
    return photo_service.list_photos(db, user=user, customer_id=customer_id)
