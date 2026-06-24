from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.risk import RiskDetectionResponse
from app.services import risk_detection_service

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/risk-flags", response_model=RiskDetectionResponse)
def get_risk_flags(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> RiskDetectionResponse:
    return risk_detection_service.detect_risks(db, user=user)
