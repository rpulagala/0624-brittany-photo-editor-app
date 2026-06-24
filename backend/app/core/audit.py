"""Audit trail helper.

Every privileged mutation (photo upload, customer update, appointment change,
message send, export) must call `record_audit_event` per
project-plan.md section 5/6. Kept as a thin service so call sites stay
one-liners and the storage mechanism (currently the audit_logs table) can
change without touching callers.
"""

from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record_audit_event(
    db: Session,
    *,
    actor_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata_=metadata or {},
        )
    )
