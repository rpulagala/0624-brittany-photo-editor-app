"""Twilio SMS client."""

from twilio.rest import Client

from app.core.config import get_settings
from app.integrations.messaging_errors import MessagingNotConfiguredError

settings = get_settings()


def send_sms(*, to: str, body: str) -> str:
    if not settings.twilio_account_sid or not settings.twilio_auth_token:
        raise MessagingNotConfiguredError("Twilio credentials are not configured")
    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    message = client.messages.create(to=to, from_=settings.twilio_from_number, body=body)
    return message.sid
