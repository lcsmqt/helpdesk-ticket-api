"""Testes de chamados: criacao, visibilidade, filtros, paginacao, status e atribuicao."""

from __future__ import annotations

from tests.conftest import auth_headers


def _open_ticket(client, headers, category_id, title="Impressora nao funciona"):
    response = client.post(
        "/tickets",
        json={"title": title, "description": "Detalhes do problema relatado", "category_id": category_id},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_requester_can_create_and_view_own_ticket(client, requester_user, category):
    headers = auth_headers(client, requester_user.email)
    ticket = _open_ticket(client, headers, category.id)
    assert ticket["status"] == "open"
    assert ticket["requester_id"] == requester_user.id

    assert client.get(f"/tickets/{ticket['id']}", headers=headers).status_code == 200


def test_ticket_creation_requires_an_existing_category(client, requester_user):
    headers = auth_headers(client, requester_user.email)
    response = client.post(
        "/tickets",
        json={"title": "X", "description": "Y", "category_id": 9999},
        headers=headers,
    )
    assert response.status_code == 404


def test_requester_cannot_view_someone_elses_ticket_but_agent_can(client, requester_user, agent_user, category):
    requester_headers = auth_headers(client, requester_user.email)
    ticket = _open_ticket(client, requester_headers, category.id)

    client.post(
        "/auth/register",
        json={"email": "outro@example.com", "full_name": "Outro", "password": "senha-forte-123"},
    )
    other_headers = auth_headers(client, "outro@example.com")
    assert client.get(f"/tickets/{ticket['id']}", headers=other_headers).status_code == 403

    agent_headers = auth_headers(client, agent_user.email)
    assert client.get(f"/tickets/{ticket['id']}", headers=agent_headers).status_code == 200


def test_list_tickets_paginates_and_scopes_by_role(client, requester_user, agent_user, category):
    requester_headers = auth_headers(client, requester_user.email)
    for i in range(3):
        _open_ticket(client, requester_headers, category.id, title=f"Chamado {i}")

    response = client.get("/tickets?page=1&page_size=2", headers=requester_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2

    agent_headers = auth_headers(client, agent_user.email)
    assert client.get("/tickets", headers=agent_headers).json()["total"] == 3


def test_status_transition_follows_the_state_machine(client, requester_user, category):
    headers = auth_headers(client, requester_user.email)
    ticket = _open_ticket(client, headers, category.id)

    response = client.patch(f"/tickets/{ticket['id']}/status", json={"status": "in_progress"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    # open -> resolved diretamente nao e uma transicao permitida:
    second_ticket = _open_ticket(client, headers, category.id, title="Outro chamado")
    response = client.patch(
        f"/tickets/{second_ticket['id']}/status", json={"status": "resolved"}, headers=headers
    )
    assert response.status_code == 409


def test_only_agent_or_admin_can_assign_a_ticket(client, requester_user, agent_user, category):
    requester_headers = auth_headers(client, requester_user.email)
    ticket = _open_ticket(client, requester_headers, category.id)

    response = client.patch(
        f"/tickets/{ticket['id']}/assign", json={"assignee_id": agent_user.id}, headers=requester_headers
    )
    assert response.status_code == 403

    agent_headers = auth_headers(client, agent_user.email)
    response = client.patch(
        f"/tickets/{ticket['id']}/assign", json={"assignee_id": agent_user.id}, headers=agent_headers
    )
    assert response.status_code == 200
    assert response.json()["assignee_id"] == agent_user.id


def test_cannot_assign_a_ticket_to_a_requester(client, requester_user, agent_user, category):
    agent_headers = auth_headers(client, agent_user.email)
    ticket = _open_ticket(client, agent_headers, category.id)

    response = client.patch(
        f"/tickets/{ticket['id']}/assign", json={"assignee_id": requester_user.id}, headers=agent_headers
    )
    assert response.status_code == 403
