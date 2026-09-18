"""Rotas de usuario: perfil proprio e administracao (somente admin)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.deps import get_current_user, require_roles
from src.models.user import Role, User
from src.schemas.user import UserOut, UserRoleUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    """Retorna os dados do usuario autenticado."""
    return current_user


@router.get("", response_model=list[UserOut], dependencies=[Depends(require_roles(Role.ADMIN))])
def list_users(db: Session = Depends(get_db)) -> list[User]:
    """Lista todos os usuarios (somente admin)."""
    return db.query(User).order_by(User.id).all()


@router.patch(
    "/{user_id}/role", response_model=UserOut, dependencies=[Depends(require_roles(Role.ADMIN))]
)
def update_user_role(user_id: int, payload: UserRoleUpdate, db: Session = Depends(get_db)) -> User:
    """Promove/altera o papel de um usuario (somente admin)."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario nao encontrado")
    user.role = payload.role
    db.commit()
    db.refresh(user)
    return user
