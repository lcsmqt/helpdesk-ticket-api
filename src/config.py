"""Configuracao da aplicacao via variaveis de ambiente (.env)."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuracoes carregadas de variaveis de ambiente / arquivo .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Helpdesk Ticket API"
    environment: str = "development"
    database_url: str = "sqlite:///./helpdesk.db"
    secret_key: str = "change-this-secret-key-in-production"
    access_token_expire_minutes: int = 60
    jwt_algorithm: str = "HS256"
    log_level: str = "INFO"
    default_page_size: int = 20
    max_page_size: int = 100
    # Cria as tabelas automaticamente ao iniciar (apenas conveniencia para
    # desenvolvimento local sem Docker/Alembic). Em produção, use sempre
    # `alembic upgrade head` e mantenha isto desligado.
    auto_create_tables: bool = False


@lru_cache
def get_settings() -> Settings:
    """Retorna as configuracoes da aplicacao (cacheadas por processo)."""
    return Settings()
