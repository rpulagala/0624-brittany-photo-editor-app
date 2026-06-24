"""Anthropic Claude client for AI Assistant features (project-spec.txt:
consultation summaries, follow-up recommendations, message drafts).

All AI calls are backend-only — the API key never reaches the client — and
every output is treated as a draft requiring human review before it's used
(project-plan.md section 8), never auto-applied.
"""

import anthropic

from app.core.config import get_settings
from app.integrations.ai_errors import AiNotConfiguredError

settings = get_settings()

MODEL = "claude-sonnet-4-6"


def generate_text(*, system_prompt: str, user_prompt: str, max_tokens: int = 400) -> str:
    if not settings.anthropic_api_key:
        raise AiNotConfiguredError("ANTHROPIC_API_KEY is not configured")

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in response.content if block.type == "text").strip()
