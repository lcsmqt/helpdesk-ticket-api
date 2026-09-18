"""Esquemas Pydantic de usuario."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from src.models.user import Role


class UserCreate(BaseModel):
    """Dados para auto-registro (sempre criado com papel 'requester')."""

    email: EmailStr
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    """Representacao publica de um usuario (nunca inclui a senha/hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime


class UserRoleUpdate(BaseModel):
    """Payload para um admin alterar o papel de um usuario."""

    role: Role
