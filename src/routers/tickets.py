"""Rotas de chamados: CRUD, filtros, paginacao, mudanca de status e atribuicao.

As excecoes de dominio (``NotFoundError``, ``ForbiddenError``,
``ConflictError``) levantadas pela camada de servico nao sao capturadas
aqui -- elas se propagam e sao convertidas em respostas HTTP pelos
exception handlers registrados em ``src/main.py``.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.deps import get_current_user, require_roles
from src.exceptions import NotFoundError
from src.models.ticket import Ticket, TicketPriority, TicketStatus
from src.models.user import Role, User
from src.schemas.ticket import (
    TicketAssign,
    TicketCreate,
    TicketOut,
    TicketPage,
    TicketStatusUpdate,
    TicketUpdate,
)
from src.services import tickets as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Ticket:
    """Abre um novo chamado (qualquer usuario autenticado)."""
    return ticket_service.create_ticket(db, current_user, payload)


@router.get("", response_model=TicketPage)
def list_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority: TicketPriority | None = Query(default=None),
    category_id: int | None = Query(default=None),
    assignee_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TicketPage:
    """Lista chamados com filtros e paginacao. Solicitantes veem apenas os proprios."""
    items, total = ticket_service.list_tickets(
        db,
        current_user,
        status_filter=status_filter,
        priority_filter=priority,
        category_id=category_id,
        assignee_id=assignee_id,
        page=page,
        page_size=page_size,
    )
    return TicketPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Ticket:
    """Obtem um chamado por id, respeitando a visibilidade por papel."""
    ticket = ticket_service.get_ticket_or_raise(db, ticket_id)
    ticket_service.ensure_can_view(ticket, current_user)
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN, Role.AGENT)),
) -> Ticket:
    """Atualiza campos de um chamado (somente agente/admin)."""
    ticket = ticket_service.get_ticket_or_raise(db, ticket_id)
    return ticket_service.update_ticket_fields(db, ticket, payload)


@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Ticket:
    """Muda o status de um chamado, respeitando a maquina de estados e a visibilidade."""
    ticket = ticket_service.get_ticket_or_raise(db, ticket_id)
    ticket_service.ensure_can_view(ticket, current_user)
    return ticket_service.change_status(db, ticket, current_user, payload.status)


@router.patch("/{ticket_id}/assign", response_model=TicketOut)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN, Role.AGENT)),
) -> Ticket:
    """Atribui um chamado a um agente/admin (somente agente/admin pode atribuir)."""
    ticket = ticket_service.get_ticket_or_raise(db, ticket_id)
    assignee = db.get(User, payload.assignee_id)
    if assignee is None:
        raise NotFoundError(f"Usuario {payload.assignee_id} nao encontrado")
    return ticket_service.assign_ticket(db, ticket, current_user, assignee)
