"""Hashing de senha (PBKDF2-HMAC-SHA256) e emissao/validacao de tokens JWT.

Usamos PBKDF2 da biblioteca padrao (`hashlib`) em vez de bcrypt/argon2 para
evitar uma dependencia com extensao nativa (que pode falhar para compilar em
alguns ambientes de CI/containers minimos). O custo computacional e ajustavel
via `_PBKDF2_ITERATIONS` e o algoritmo e amplamente aceito pelo OWASP para
hashing de senha. Ver docs/ARCHITECTURE.md para a discussao completa do
trade-off e o roadmap de migracao para argon2id.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from src.config import get_settings

settings = get_settings()

_PBKDF2_ITERATIONS = 200_000
_ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Gera um hash de senha no formato 'algoritmo$iteracoes$salt$hash' (hex)."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _PBKDF2_ITERATIONS
    )
    return f"{_ALGORITHM}${_PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifica uma senha em texto puro contra um hash gerado por ``hash_password``."""
    try:
        algorithm, iterations_str, salt, expected_hex = stored_hash.split("$")
    except ValueError:
        return False
    if algorithm != _ALGORITHM:
        return False

    iterations = int(iterations_str)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations)
    return hmac.compare_digest(digest.hex(), expected_hex)


def create_access_token(subject: str, extra_claims: dict[str, Any] | None = None) -> str:
    """Cria um JWT de acesso contendo ``subject`` (o id do usuario) como ``sub``."""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica e valida um JWT, levantando ``jwt.PyJWTError`` se invalido/expirado."""
    return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
