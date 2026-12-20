from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_environment: Literal["development", "production"] = "development"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    auth_rate_limit_secret: SecretStr | None = None
    session_lifetime_seconds: int = Field(
        default=3_600,
        gt=0,
        le=2_592_000,
    )
    email_base_url: str = "http://127.0.0.1:3000"
    email_from: str = "no-reply@finsight.local"
    smtp_host: str = "127.0.0.1"
    smtp_port: int = Field(default=1025, gt=0, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = False
    email_verification_ttl_minutes: int = Field(default=60, gt=0, le=1440)
    password_reset_ttl_minutes: int = Field(default=20, gt=0, le=120)
    postgres_user: str = "finsight"
    postgres_password: SecretStr | None = None
    postgres_db: str = "finsight"
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_sslmode: Literal[
        "disable",
        "allow",
        "prefer",
        "require",
        "verify-ca",
        "verify-full",
    ] = "prefer"
    postgres_sslrootcert: str | None = None
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.app_environment == "production":
            secret = self.auth_rate_limit_secret
            if (
                secret is None
                or len(secret.get_secret_value().strip()) < 32
            ):
                raise ValueError(
                    "AUTH_RATE_LIMIT_SECRET must contain at least 32 characters "
                    "in production"
                )
            if (
                self.postgres_password is None
                or len(self.postgres_password.get_secret_value()) < 16
            ):
                raise ValueError(
                    "POSTGRES_PASSWORD must contain at least 16 characters "
                    "in production"
                )
            if self.postgres_sslmode != "verify-full":
                raise ValueError(
                    "Production PostgreSQL connections require POSTGRES_SSLMODE="
                    "verify-full"
                )
            if not self.postgres_sslrootcert:
                raise ValueError(
                    "POSTGRES_SSLROOTCERT must identify the trusted database CA "
                    "in production"
                )
            if not self.cors_origins or any(
                urlsplit(origin).scheme != "https"
                or not urlsplit(origin).netloc
                or origin == "*"
                for origin in self.cors_origins
            ):
                raise ValueError(
                    "Production CORS origins must be explicit HTTPS origins"
                )
            if urlsplit(self.email_base_url).scheme != "https":
                raise ValueError("EMAIL_BASE_URL must use HTTPS in production")
            if self.session_lifetime_seconds > 86_400:
                raise ValueError(
                    "Production sessions may not exceed 24 hours"
                )
            if (
                not self.smtp_host.strip()
                or not self.email_from.strip()
                or not self.smtp_username
                or self.smtp_password is None
                or not self.smtp_password.get_secret_value()
                or not self.smtp_starttls
            ):
                raise ValueError(
                    "Production email requires SMTP credentials and STARTTLS"
                )
        return self

    @property
    def session_cookie_name(self) -> str:
        if self.app_environment == "production":
            return "__Host-finsight_session"
        return "finsight_session"

    @property
    def session_cookie_secure(self) -> bool:
        return self.app_environment == "production"

    def database_url(self) -> URL:
        if self.postgres_password is None or not self.postgres_password.get_secret_value():
            raise ValueError("POSTGRES_PASSWORD must be configured to connect to PostgreSQL")
        query = {"sslmode": self.postgres_sslmode}
        if self.postgres_sslrootcert:
            query["sslrootcert"] = self.postgres_sslrootcert
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
            query=query,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
