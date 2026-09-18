"""Modelos ORM (SQLAlchemy) do dominio de helpdesk.

Importar este pacote garante que todas as classes de modelo sejam
registradas no metadata do SQLAlchemy antes de qualquer `create_all`,
migracao do Alembic ou resolucao de `relationship()` por nome de classe.
"""

from src.models.category import Category
from src.models.comment import Comment
from src.models.ticket import Ticket, TicketPriority, TicketStatus
from src.models.ticket_event import TicketEvent
from src.models.user import Role, User

__all__ = [
    "Category",
    "Comment",
    "Role",
    "Ticket",
    "TicketEvent",
    "TicketPriority",
    "TicketStatus",
    "User",
]
