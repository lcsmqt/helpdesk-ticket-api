"""Esquemas Pydantic de autenticacao."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    """Corpo da requisicao de login (e-mail e senha em texto puro, via HTTPS)."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Resposta do login: token de acesso JWT."""

    access_token: str
    token_type: str = "bearer"
