"""Modelo de usuario e papeis (RBAC)."""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class Role(str, enum.Enum):
    """Papel do usuario, usado para controle de acesso baseado em papel (RBAC)."""

    ADMIN = "admin"
    AGENT = "agent"
    REQUESTER = "requester"


class User(Base):
    """Usuario da aplicacao (administrador, agente ou solicitante)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role, name="role"), nullable=False, default=Role.REQUESTER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    tickets_requested = relationship(
        "Ticket", foreign_keys="Ticket.requester_id", back_populates="requester"
    )
    tickets_assigned = relationship(
        "Ticket", foreign_keys="Ticket.assignee_id", back_populates="assignee"
    )
