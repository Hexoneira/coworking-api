from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_name: str = "coworking-api"
    log_level: str = "INFO"

    database_url: str = Field(default="postgresql+psycopg://user:password@localhost:5432/coworking")
    redis_url: str = Field(default="redis://localhost:6379/0")

    session_cookie_name: str = "session"
    csrf_cookie_name: str = "csrf_token"
    csrf_header_name: str = "X-CSRF-Token"
    session_ttl_seconds: int = 28800
    secure_cookies: bool = False
    cors_origins: str = "http://localhost:3000"

    bootstrap_admin_document_number: str = ""
    bootstrap_admin_email: str = ""
    bootstrap_admin_first_name: str = ""
    bootstrap_admin_last_name: str = ""

    @field_validator("cors_origins")
    @classmethod
    def normalize_cors_origins(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if not raw:
            return []
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


settings = Settings()
