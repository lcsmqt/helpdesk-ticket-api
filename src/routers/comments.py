"""Rotas de comentarios em chamados."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.deps import get_current_user
from src.models.comment import Comment
from src.models.user import User
from src.schemas.comment import CommentCreate, CommentOut
from src.services import tickets as ticket_service

router = APIRouter(prefix="/tickets/{ticket_id}/comments", tags=["comments"])


@router.get("", response_model=list[CommentOut])
def list_comments(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Comment]:
    """Lista comentarios de um chamado (respeita a visibilidade do chamado)."""
    ticket = ticket_service.get_ticket_or_raise(db, ticket_id)
    ticket_service.ensure_can_view(ticket, current_user)
    return (
        db.query(Comment).filter(Comment.ticket_id == ticket_id).order_by(Comment.created_at).all()
    )


@router.post("", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def create_comment(
    ticket_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Comment:
    """Adiciona um comentario a um chamado (respeita a visibilidade do chamado)."""
    ticket = ticket_service.get_ticket_or_raise(db, ticket_id)
    ticket_service.ensure_can_view(ticket, current_user)

    comment = Comment(ticket_id=ticket_id, author_id=current_user.id, body=payload.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment
