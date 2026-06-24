class AiNotConfiguredError(RuntimeError):
    """Raised when ANTHROPIC_API_KEY hasn't been set yet — see
    project-plan.md section 13."""
