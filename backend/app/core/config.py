from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, EmailStr, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore', env_ignore_empty=True)

    app_name: str = 'Smart Hospital Queue Management System'
    api_prefix: str = '/api'
    secret_key: str = Field(default='change-me-in-production', min_length=16)
    algorithm: str = 'HS256'
    access_token_expire_minutes: int = 60 * 12
    database_url: str = 'postgresql+psycopg://postgres:postgres@db:5432/hospital_queue'
    environment: Literal['development', 'staging', 'production', 'test'] = 'development'
    frontend_url: AnyHttpUrl | str = 'http://localhost:5173'
    default_hospital_name: str = 'CityCare Demo Hospital'
    default_admin_email: EmailStr = 'admin@citycare.health'
    default_admin_password: str = 'Admin@12345'
    enable_demo_seed: bool = True
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_sender: EmailStr | None = None
    sms_webhook_url: str | None = None
    auto_skip_minutes: int = 25
    delayed_slot_minutes: int = 10
    default_consultation_minutes: int = 12
    ws_heartbeat_seconds: int = 20

    @field_validator('database_url', mode='before')
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if not isinstance(value, str):
            return value
        if value.startswith('postgres://'):
            return value.replace('postgres://', 'postgresql+psycopg://', 1)
        if value.startswith('postgresql://'):
            return value.replace('postgresql://', 'postgresql+psycopg://', 1)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
