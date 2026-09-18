"""Testes de registro e login."""

from __future__ import annotations


def test_register_creates_a_requester_by_default(client):
    response = client.post(
        "/auth/register",
        json={"email": "novo@example.com", "full_name": "Novo Usuario", "password": "senha-forte-123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "requester"
    assert "hashed_password" not in body
    assert "password" not in body


def test_register_rejects_a_duplicate_email(client):
    payload = {"email": "dup@example.com", "full_name": "Dup", "password": "senha-forte-123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409


def test_login_succeeds_with_the_correct_password(client):
    client.post(
        "/auth/register",
        json={"email": "login@example.com", "full_name": "Login", "password": "senha-forte-123"},
    )
    response = client.post("/auth/login", json={"email": "login@example.com", "password": "senha-forte-123"})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_rejects_the_wrong_password(client):
    client.post(
        "/auth/register",
        json={"email": "wrong@example.com", "full_name": "Wrong", "password": "senha-forte-123"},
    )
    response = client.post("/auth/login", json={"email": "wrong@example.com", "password": "senha-errada"})
    assert response.status_code == 401


def test_protected_route_requires_a_token(client):
    assert client.get("/users/me").status_code == 401
