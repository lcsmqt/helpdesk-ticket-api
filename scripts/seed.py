#!/usr/bin/env python3
"""Popula o banco com dados de demonstracao: um admin, um agente, categorias e chamados.

Uso:
    python scripts/seed.py

Le ``DATABASE_URL`` do ambiente/``.env`` (via ``src.config``), assim como a
propria aplicacao -- rode `alembic upgrade head` antes, contra um Postgres
"de verdade", ou defina ``AUTO_CREATE_TABLES=true``/SQLite para testar rapido.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.database import Base, SessionLocal, engine
from src.models.category import Category
from src.models.ticket import Ticket, TicketPriority
from src.models.user import Role, User
from src.security import hash_password


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Banco ja possui dados; nada a fazer.")
            return

        admin = User(
            email="admin@helpdesk.example",
            full_name="Administrador",
            hashed_password=hash_password("admin12345"),
            role=Role.ADMIN,
        )
        agent = User(
            email="agente@helpdesk.example",
            full_name="Agente de Suporte",
            hashed_password=hash_password("agente12345"),
            role=Role.AGENT,
        )
        requester = User(
            email="solicitante@helpdesk.example",
            full_name="Colaborador Solicitante",
            hashed_password=hash_password("solicitante12345"),
            role=Role.REQUESTER,
        )
        db.add_all([admin, agent, requester])
        db.flush()

        rede = Category(name="Rede", description="Problemas de conectividade e rede")
        hardware = Category(name="Hardware", description="Defeitos em equipamentos")
        acessos = Category(name="Acessos", description="Solicitacoes de acesso a sistemas")
        db.add_all([rede, hardware, acessos])
        db.flush()

        db.add(
            Ticket(
                title="Sem acesso a VPN",
                description="Nao consigo conectar na VPN da empresa desde ontem.",
                category_id=rede.id,
                requester_id=requester.id,
                priority=TicketPriority.HIGH,
            )
        )
        db.commit()

        print("Dados de demonstracao criados:")
        print("  admin@helpdesk.example / admin12345")
        print("  agente@helpdesk.example / agente12345")
        print("  solicitante@helpdesk.example / solicitante12345")
    finally:
        db.close()


if __name__ == "__main__":
    main()
