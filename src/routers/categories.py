"""Rotas de categorias de chamado."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.deps import get_current_user, require_roles
from src.models.category import Category
from src.models.user import Role
from src.schemas.category import CategoryCreate, CategoryOut

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), _current_user=Depends(get_current_user)) -> list[Category]:
    """Lista categorias disponiveis (qualquer usuario autenticado)."""
    return db.query(Category).order_by(Category.name).all()


@router.post(
    "",
    response_model=CategoryOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(Role.ADMIN))],
)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> Category:
    """Cria uma categoria (somente admin)."""
    existing = db.query(Category).filter(Category.name == payload.name).first()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Categoria ja existe")

    category = Category(name=payload.name, description=payload.description)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category
