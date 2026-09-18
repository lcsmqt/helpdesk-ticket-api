"""Testes de comentarios em chamados."""

from __future__ import annotations

from tests.conftest import auth_headers


def test_requester_can_comment_on_their_own_ticket(client, requester_user, category):
    headers = auth_headers(client, requester_user.email)
    ticket = client.post(
        "/tickets",
        json={"title": "T", "description": "D", "category_id": category.id},
        headers=headers,
    ).json()

    response = client.post(f"/tickets/{ticket['id']}/comments", json={"body": "Alguma novidade?"}, headers=headers)
    assert response.status_code == 201

    listing = client.get(f"/tickets/{ticket['id']}/comments", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_requester_cannot_comment_on_someone_elses_ticket(client, requester_user, category):
    requester_headers = auth_headers(client, requester_user.email)
    ticket = client.post(
        "/tickets",
        json={"title": "T", "description": "D", "category_id": category.id},
        headers=requester_headers,
    ).json()

    client.post(
        "/auth/register",
        json={"email": "outro2@example.com", "full_name": "Outro2", "password": "senha-forte-123"},
    )
    other_headers = auth_headers(client, "outro2@example.com")

    response = client.post(f"/tickets/{ticket['id']}/comments", json={"body": "x"}, headers=other_headers)
    assert response.status_code == 403


def test_agent_can_comment_on_any_ticket(client, requester_user, agent_user, category):
    requester_headers = auth_headers(client, requester_user.email)
    ticket = client.post(
        "/tickets",
        json={"title": "T", "description": "D", "category_id": category.id},
        headers=requester_headers,
    ).json()

    agent_headers = auth_headers(client, agent_user.email)
    response = client.post(f"/tickets/{ticket['id']}/comments", json={"body": "Estou olhando"}, headers=agent_headers)
    assert response.status_code == 201
