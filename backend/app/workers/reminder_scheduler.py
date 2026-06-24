"""Reminder dispatch job.

Intended to run on a recurring schedule (APScheduler in-process for Phase 1;
revisit for a dedicated worker if volume grows) and evaluate due
reminder_rules against upcoming appointments, sending via the sms/email
integrations. Reminder rule model lands with the Phase 1 reminders work;
this is a placeholder entrypoint so the worker package + scheduling wiring
exists from the start.
"""


def dispatch_due_reminders() -> None:
    raise NotImplementedError("Reminder rules model and dispatch logic not yet implemented")
