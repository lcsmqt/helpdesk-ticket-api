"""Regras de negocio de chamados: criacao, filtros, maquina de estados, atribuicao.

Esta camada nao conhece FastAPI/HTTP -- recebe uma sessao de banco e objetos
de dominio, e levanta excecoes de `src.exceptions` que os routers traduzem
para respostas HTTP. Isso mantem a logica testavel sem precisar de um
cliente HTTP e reutilizavel por outras interfaces (CLI, worker, etc.).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions import ConflictError, ForbiddenError, NotFoundError
from src.models.category import Category
from src.models.ticket import Ticket, TicketPriority, TicketStatus
from src.models.ticket_event import TicketEvent
from src.models.user import Role, User
from src.schemas.ticket import TicketCreate, TicketUpdate

# Transicoes de status permitidas (chave = status atual, valor = destinos possiveis).
# 'closed' e terminal: nenhuma transicao sai dele por esta API (reabertura
# ficaria a cargo de um endpoint administrativo separado -- ver roadmap).
ALLOWED_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.OPEN: {TicketStatus.IN_PROGRESS, TicketStatus.CLOSED},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED, TicketStatus.OPEN, TicketStatus.CLOSED},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
    TicketStatus.CLOSED: set(),
}


def _log_event(
    db: Session, ticket: Ticket, actor: User, event_type: str, from_value: str | None, to_value: str | None
) -> None:
    db.add(
        TicketEvent(
            ticket_id=ticket.id,
            actor_id=actor.id,
            event_type=event_type,
            from_value=from_value,
            to_value=to_value,
        )
    )


def create_ticket(db: Session, requester: User, payload: TicketCreate) -> Ticket:
    """Cria um chamado; qualquer usuario autenticado pode abrir um chamado."""
    category = db.get(Category, payload.category_id)
    if category is None:
        raise NotFoundError(f"Categoria {payload.category_id} nao encontrada")

    ticket = Ticket(
        title=payload.title,
        description=payload.description,
        category_id=payload.category_id,
        priority=payload.priority,
        requester_id=requester.id,
    )
    db.add(ticket)
    db.flush()
    _log_event(db, ticket, requester, "created", None, TicketStatus.OPEN.value)
    db.commit()
    db.refresh(ticket)
    return ticket


def get_ticket_or_raise(db: Session, ticket_id: int) -> Ticket:
    """Busca um chamado por id ou levanta ``NotFoundError``."""
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise NotFoundError(f"Chamado {ticket_id} nao encontrado")
    return ticket


def ensure_can_view(ticket: Ticket, user: User) -> None:
    """Solicitantes so podem ver os proprios chamados; agentes/admins veem todos."""
    if user.role == Role.REQUESTER and ticket.requester_id != user.id:
        raise ForbiddenError("Voce so pode visualizar ou comentar em seus proprios chamados")


def list_tickets(
    db: Session,
    current_user: User,
    *,
    status_filter: TicketStatus | None,
    priority_filter: TicketPriority | None,
    category_id: int | None,
    assignee_id: int | None,
    page: int,
    page_size: int,
) -> tuple[list[Ticket], int]:
    """Lista chamados com filtros e paginacao, restrito por papel do usuario."""
    query = select(Ticket)

    if current_user.role == Role.REQUESTER:
        query = query.where(Ticket.requester_id == current_user.id)

    if status_filter is not None:
        query = query.where(Ticket.status == status_filter)
    if priority_filter is not None:
        query = query.where(Ticket.priority == priority_filter)
    if category_id is not None:
        query = query.where(Ticket.category_id == category_id)
    if assignee_id is not None:
        query = query.where(Ticket.assignee_id == assignee_id)

    total = len(db.execute(query).scalars().all())

    paginated = query.order_by(Ticket.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = list(db.execute(paginated).scalars().all())
    return items, total


def update_ticket_fields(db: Session, ticket: Ticket, payload: TicketUpdate) -> Ticket:
    """Aplica uma atualizacao parcial dos campos editaveis de um chamado."""
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ticket, field, value)
    db.commit()
    db.refresh(ticket)
    return ticket


def change_status(db: Session, ticket: Ticket, actor: User, new_status: TicketStatus) -> Ticket:
    """Aplica uma transicao de status, validando a maquina de estados do chamado."""
    if new_status not in ALLOWED_TRANSITIONS.get(ticket.status, set()):
        raise ConflictError(
            f"Transicao de '{ticket.status.value}' para '{new_status.value}' nao e permitida"
        )

    old_status = ticket.status
    ticket.status = new_status
    if new_status == TicketStatus.RESOLVED:
        ticket.resolved_at = datetime.now(timezone.utc)
    _log_event(db, ticket, actor, "status_changed", old_status.value, new_status.value)
    db.commit()
    db.refresh(ticket)
    return ticket


def assign_ticket(db: Session, ticket: Ticket, actor: User, assignee: User) -> Ticket:
    """Atribui um chamado a um agente ou administrador (nunca a um solicitante)."""
    if assignee.role == Role.REQUESTER:
        raise ForbiddenError("Um chamado so pode ser atribuido a um agente ou administrador")

    old_assignee = str(ticket.assignee_id) if ticket.assignee_id else None
    ticket.assignee_id = assignee.id
    _log_event(db, ticket, actor, "assigned", old_assignee, str(assignee.id))
    db.commit()
    db.refresh(ticket)
    return ticket
