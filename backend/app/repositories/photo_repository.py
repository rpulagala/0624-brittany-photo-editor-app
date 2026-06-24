import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.photo import Photo


def list_photos_for_customer(db: Session, *, customer_id: uuid.UUID) -> list[Photo]:
    stmt = select(Photo).where(Photo.customer_id == customer_id).order_by(Photo.upload_date)
    return list(db.execute(stmt).scalars())


def create_photo(db: Session, *, photo: Photo) -> Photo:
    db.add(photo)
    db.flush()
    return photo
