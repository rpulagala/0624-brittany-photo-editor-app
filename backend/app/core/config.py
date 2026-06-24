from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/hair_platform"

    # Auth provider (Clerk or Auth0) — webhook/session verification config
    auth_provider: str = "clerk"
    auth_jwks_url: str = ""
    auth_issuer: str = ""
    auth_audience: str = ""

    # Storage (S3 or Cloudflare R2 — both expose an S3-compatible API)
    storage_bucket: str = ""
    storage_endpoint_url: str = ""
    storage_access_key_id: str = ""
    storage_secret_access_key: str = ""
    storage_region: str = "auto"

    # Messaging
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    sendgrid_api_key: str = ""
    sendgrid_from_email: str = ""

    # AI provider
    anthropic_api_key: str = ""

    cors_allow_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
