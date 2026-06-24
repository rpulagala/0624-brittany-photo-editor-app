import mimetypes
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import CurrentUser, Role
from app.integrations.storage import (
    StorageNotConfiguredError,
    generate_presigned_get_url,
    generate_presigned_put_url,
)
from app.models.customer import Customer
from app.models.photo import Photo
from app.repositories import customer_repository, photo_repository
from app.schemas.photo import SUBTYPES_BY_CATEGORY, PhotoConfirm, PhotoRead, PhotoUploadRequest

# Mirrors who can perform each action in project-spec.txt's role tables:
# stylists upload simulations/after-photos, front desk/customers handle the
# initial before-photo set, admin can do anything.
_UPLOAD_ROLES_BY_CATEGORY: dict[str, set[Role]] = {
    "before": {Role.ADMIN, Role.FRONT_DESK, Role.STYLIST, Role.CUSTOMER},
    "simulation": {Role.ADMIN, Role.STYLIST},
    "result": {Role.ADMIN, Role.STYLIST},
}

PRESIGN_EXPIRES_IN = 300


def _get_accessible_customer(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> Customer:
    """Reuses customer scoping (admin: all, stylist: assigned only, customer:
    self only, front desk: all) so photo access follows the same boundaries
    as the customer record itself."""
    customer = customer_repository.get_customer(db, user=user, customer_id=customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def _ensure_can_upload(*, user: CurrentUser, category: str) -> None:
    if user.role not in _UPLOAD_ROLES_BY_CATEGORY[category]:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Role '{user.role}' is not permitted to upload '{category}' photos",
        )


def _ensure_valid_subtype(*, category: str, subtype: str) -> None:
    if subtype not in SUBTYPES_BY_CATEGORY[category]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"'{subtype}' is not a valid subtype for category '{category}'",
        )


def request_upload(
    db: Session, *, user: CurrentUser, customer_id: uuid.UUID, payload: PhotoUploadRequest
):
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    _ensure_can_upload(user=user, category=payload.category)
    _ensure_valid_subtype(category=payload.category, subtype=payload.subtype)

    extension = mimetypes.guess_extension(payload.content_type) or ".jpg"
    storage_key = f"customers/{customer_id}/{payload.category}/{uuid.uuid4()}{extension}"
    upload_url = generate_presigned_put_url(object_key=storage_key, expires_in=PRESIGN_EXPIRES_IN)
    return {"upload_url": upload_url, "storage_key": storage_key, "expires_in": PRESIGN_EXPIRES_IN}


def confirm_upload(
    db: Session, *, user: CurrentUser, customer_id: uuid.UUID, payload: PhotoConfirm
) -> PhotoRead:
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    _ensure_can_upload(user=user, category=payload.category)
    _ensure_valid_subtype(category=payload.category, subtype=payload.subtype)

    expected_prefix = f"customers/{customer_id}/{payload.category}/"
    if not payload.storage_key.startswith(expected_prefix):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "storage_key does not match this customer/category"
        )

    photo = Photo(
        customer_id=customer_id,
        category=payload.category,
        subtype=payload.subtype,
        storage_key=payload.storage_key,
        uploaded_by=user.id,
        notes=payload.notes,
    )
    photo_repository.create_photo(db, photo=photo)
    record_audit_event(
        db,
        actor_id=user.id,
        action="photo.upload",
        entity_type="photo",
        entity_id=str(photo.id),
        metadata={"category": payload.category, "subtype": payload.subtype},
    )
    db.commit()
    return _to_read_model(photo)


def list_photos(db: Session, *, user: CurrentUser, customer_id: uuid.UUID) -> list[PhotoRead]:
    _get_accessible_customer(db, user=user, customer_id=customer_id)
    photos = photo_repository.list_photos_for_customer(db, customer_id=customer_id)
    return [_to_read_model(photo) for photo in photos]


def _to_read_model(photo: Photo) -> PhotoRead:
    # The upload itself (DB row + audit log) already succeeded by the time
    # this runs — a missing/misconfigured storage backend should degrade
    # the view link to null, not turn a successful upload into an error.
    try:
        view_url = generate_presigned_get_url(object_key=photo.storage_key, expires_in=PRESIGN_EXPIRES_IN)
    except StorageNotConfiguredError:
        view_url = None

    return PhotoRead(
        id=photo.id,
        customer_id=photo.customer_id,
        category=photo.category,
        subtype=photo.subtype,
        uploaded_by=photo.uploaded_by,
        upload_date=photo.upload_date,
        notes=photo.notes,
        view_url=view_url,
    )
