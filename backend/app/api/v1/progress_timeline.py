import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.progress_timeline import ProgressTimelineResponse
from app.services import progress_timeline_service

router = APIRouter(prefix="/customers/{customer_id}/progress-timeline", tags=["progress-timeline"])


@router.get("", response_model=ProgressTimelineResponse)
def get_progress_timeline(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> ProgressTimelineResponse:
    return progress_timeline_service.get_progress_timeline(db, user=user, customer_id=customer_id)
