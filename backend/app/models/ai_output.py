import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import uuid_pk

AiOutputType = Enum(
    "consultation_summary",
    "followup_recommendation",
    "message_draft",
    "risk_flag",
    name="ai_output_type",
)


class AiOutput(Base):
    """Traceability log for AI-generated content (project-plan.md section
    8) — every AI call is recorded here, since outputs are drafts requiring
    human review, not auto-applied actions."""

    __tablename__ = "ai_outputs"

    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False
    )
    type: Mapped[str] = mapped_column(AiOutputType, nullable=False)
    input_ref: Mapped[str | None] = mapped_column(String(255))
    output: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
