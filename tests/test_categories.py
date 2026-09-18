"""Testes de categorias de chamado."""

from __future__ import annotations

from tests.conftest import auth_headers


def test_any_authenticated_user_can_list_categories(client, requester_user, category):
    headers = auth_headers(client, requester_user.email)
    response = client.get("/categories", headers=headers)
    assert response.status_code == 200
    assert any(item["name"] == category.name for item in response.json())


def test_only_admin_can_create_a_category(client, requester_user, admin_user):
    requester_headers = auth_headers(client, requester_user.email)
    assert client.post("/categories", json={"name": "Hardware"}, headers=requester_headers).status_code == 403

    admin_headers = auth_headers(client, admin_user.email)
    assert client.post("/categories", json={"name": "Hardware"}, headers=admin_headers).status_code == 201


def test_cannot_create_a_duplicate_category(client, admin_user, category):
    headers = auth_headers(client, admin_user.email)
    response = client.post("/categories", json={"name": category.name}, headers=headers)
    assert response.status_code == 409
