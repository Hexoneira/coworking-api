from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "coworking"
    postgres_user: str = "coworking"
    postgres_password: str = "coworking"
    database_url: str = "postgresql+psycopg://coworking:coworking@localhost:5432/coworking"

    jwt_secret: str = "change-me-super-secret"
    jwt_algorithm: str = "HS256"
    jwt_expires_in: int = 3600

    totp_issuer: str = "Coworking"
    default_visit_space_id: str = "ESP01"


settings = Settings()
