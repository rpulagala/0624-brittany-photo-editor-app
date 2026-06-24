from fastapi import APIRouter

from app.api.v1 import (
    appointments,
    consultation_notes,
    customers,
    dashboard,
    health,
    message_generation,
    message_templates,
    messages,
    photos,
    progress_timeline,
    reports,
    risk_detection,
)

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(customers.router)
router.include_router(appointments.router)
router.include_router(photos.router)
router.include_router(message_templates.router)
router.include_router(messages.router)
router.include_router(dashboard.router)
router.include_router(progress_timeline.router)
router.include_router(risk_detection.router)
router.include_router(consultation_notes.router)
router.include_router(message_generation.router)
router.include_router(reports.router)
