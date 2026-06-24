"""SendGrid email client."""

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core.config import get_settings
from app.integrations.messaging_errors import MessagingNotConfiguredError

settings = get_settings()


def send_email(*, to: str, subject: str, html_content: str) -> int:
    if not settings.sendgrid_api_key:
        raise MessagingNotConfiguredError("SendGrid credentials are not configured")
    message = Mail(
        from_email=settings.sendgrid_from_email,
        to_emails=to,
        subject=subject,
        html_content=html_content,
    )
    client = SendGridAPIClient(settings.sendgrid_api_key)
    response = client.send(message)
    return response.status_code
