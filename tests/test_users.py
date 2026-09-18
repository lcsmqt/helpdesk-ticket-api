"""Testes de administracao de usuarios (RBAC)."""

from __future__ import annotations

from tests.conftest import auth_headers


def test_admin_can_list_users(client, admin_user, requester_user):
    headers = auth_headers(client, admin_user.email)
    response = client.get("/users", headers=headers)
    assert response.status_code == 200
    emails = {item["email"] for item in response.json()}
    assert {admin_user.email, requester_user.email} <= emails


def test_requester_cannot_list_users(client, requester_user):
    headers = auth_headers(client, requester_user.email)
    assert client.get("/users", headers=headers).status_code == 403


def test_admin_can_promote_a_user_role(client, admin_user, requester_user):
    headers = auth_headers(client, admin_user.email)
    response = client.patch(f"/users/{requester_user.id}/role", json={"role": "agent"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["role"] == "agent"


def test_me_endpoint_returns_the_authenticated_user(client, agent_user):
    headers = auth_headers(client, agent_user.email)
    response = client.get("/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == agent_user.email
