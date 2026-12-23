"""Application settings, read from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database. Local development uses SQLite. Production uses PostgreSQL, e.g.
    # postgresql+psycopg://user:pass@host:5432/department
    database_url: str = "sqlite:///./department.db"

    # Comma-separated list of allowed browser origins.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Sign-in.
    # dev_auth=True keeps the app runnable without Firebase credentials.
    # Set dev_auth=False in production and give firebase_credentials_file.
    dev_auth: bool = True
    dev_auth_secret: str = "change-me-in-production"
    firebase_project_id: str = ""
    firebase_credentials_file: str = ""

    # Role assignment (TRD 4.1).
    college_domain: str = "rgmcet.edu.in"
    hod_email: str = "hodcseds@rgmcet.edu.in"

    # Storage. The provider is chosen later. Local disk for now.
    storage_backend: str = "local"
    storage_dir: str = "./var/attachments"

    # Attachments.
    max_attachment_bytes: int = 10 * 1024 * 1024
    attachment_lifetime_months: int = 6

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
