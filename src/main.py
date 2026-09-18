"""Ponto de entrada da aplicacao FastAPI: cria o app, registra routers e handlers."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src import models  # noqa: F401 - garante que todos os modelos sejam registrados
from src.config import get_settings
from src.database import Base, engine
from src.exceptions import ConflictError, DomainError, ForbiddenError, NotFoundError
from src.logging_setup import configure_logging
from src.routers import auth, categories, comments, tickets, users

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Cria e configura a instancia da aplicacao FastAPI."""
    app = FastAPI(
        title=settings.app_name,
        description="API de central de atendimento de TI (helpdesk) com autenticacao JWT e RBAC.",
        version="1.0.0",
    )

    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(categories.router)
    app.include_router(tickets.router)
    app.include_router(comments.router)

    @app.exception_handler(NotFoundError)
    async def handle_not_found(request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ForbiddenError)
    async def handle_forbidden(request: Request, exc: ForbiddenError) -> JSONResponse:
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(ConflictError)
    async def handle_conflict(request: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(DomainError)
    async def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        # Qualquer excecao de dominio nao mapeada acima cai aqui como 400 e e logada
        # para investigacao -- nunca deve alcancar o cliente como um 500 sem contexto.
        logger.warning("Erro de dominio nao mapeado explicitamente: %s", exc)
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.get("/health", tags=["health"])
    def health_check() -> dict[str, str]:
        """Endpoint de healthcheck, usado pelo Docker Compose."""
        return {"status": "ok"}

    return app


app = create_app()

if settings.auto_create_tables:
    # Conveniencia apenas para desenvolvimento local sem Docker/Alembic.
    # Em produção, use sempre `alembic upgrade head`.
    Base.metadata.create_all(bind=engine)
