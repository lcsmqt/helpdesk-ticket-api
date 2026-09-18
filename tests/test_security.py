"""Testes das funcoes de hashing de senha e emissao/validacao de JWT."""

from __future__ import annotations

import jwt
import pytest

from src.security import create_access_token, decode_access_token, hash_password, verify_password


def test_hash_password_uses_a_different_salt_each_time():
    first = hash_password("senha-forte-123")
    second = hash_password("senha-forte-123")
    assert first != second


def test_verify_password_accepts_the_correct_password():
    hashed = hash_password("senha-forte-123")
    assert verify_password("senha-forte-123", hashed) is True


def test_verify_password_rejects_the_wrong_password():
    hashed = hash_password("senha-forte-123")
    assert verify_password("senha-errada", hashed) is False


def test_verify_password_rejects_a_malformed_hash():
    assert verify_password("qualquer", "hash-invalido-sem-formato") is False


def test_create_and_decode_access_token_round_trip():
    token = create_access_token(subject="42", extra_claims={"role": "admin"})
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "admin"


def test_decode_access_token_rejects_a_tampered_token():
    token = create_access_token(subject="42")
    tampered = token[:-1] + ("a" if token[-1] != "a" else "b")
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(tampered)
