"""Fixtures compartilhadas: app de teste com SQLite em memoria e usuarios de cada papel.

Cada teste recebe seu proprio banco SQLite em memoria (via ``StaticPool``,
para que a mesma conexao seja reaproveitada durante o teste) e o app FastAPI
tem sua dependencia ``get_db`` sobrescrita para usar essa sessao -- nenhum
teste toca um Postgres real nem depende de rede.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src import models  # noqa: F401 - garante que os modelos sejam registrados
from src.database import Base, get_db
from src.main import app
from src.models.category import Category
from src.models.user import Role, User
from src.security import hash_password

DEFAULT_PASSWORD = "senha-forte-123"


@pytest.fixture()
def db_session():
    """Cria um banco SQLite isolado em memoria para um unico teste."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session):
    """Cliente de teste do FastAPI, usando o banco isolado de ``db_session``."""

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _create_user(db_session: Session, email: str, role: Role, password: str = DEFAULT_PASSWORD) -> User:
    user = User(
        email=email,
        full_name=email.split("@")[0].capitalize(),
        hashed_password=hash_password(password),
        role=role,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def admin_user(db_session: Session) -> User:
    return _create_user(db_session, "admin@example.com", Role.ADMIN)


@pytest.fixture()
def agent_user(db_session: Session) -> User:
    return _create_user(db_session, "agent@example.com", Role.AGENT)


@pytest.fixture()
def requester_user(db_session: Session) -> User:
    return _create_user(db_session, "requester@example.com", Role.REQUESTER)


@pytest.fixture()
def category(db_session: Session) -> Category:
    cat = Category(name="Rede", description="Problemas de rede e conectividade")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)
    return cat


def auth_headers(client: TestClient, email: str, password: str = DEFAULT_PASSWORD) -> dict[str, str]:
    """Faz login e retorna o header ``Authorization: Bearer <token>`` pronto para uso."""
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
