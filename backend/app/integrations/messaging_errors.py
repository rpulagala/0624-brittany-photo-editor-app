class MessagingNotConfiguredError(RuntimeError):
    """Raised when Twilio/SendGrid credentials haven't been set yet — see
    project-plan.md section 13."""
