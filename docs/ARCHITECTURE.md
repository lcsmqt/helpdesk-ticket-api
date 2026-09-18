# Arquitetura do Helpdesk Ticket API

## Visao Geral

A API segue uma arquitetura em camadas simples: **routers** (HTTP) -> **services** (regras de negocio) -> **models** (ORM) -> **banco**. Cada camada só conhece a camada imediatamente abaixo, o que torna a logica de negocio testavel sem precisar de um cliente HTTP.

## Componentes Principais

- `src/models/`: entidades SQLAlchemy (`User`, `Category`, `Ticket`, `Comment`, `TicketEvent`) no estilo declarativo tipado (`Mapped`/`mapped_column`) do SQLAlchemy 2.0.
- `src/schemas/`: esquemas Pydantic que validam entrada e formatam saida -- nunca expõem `hashed_password` nem detalhes internos do ORM.
- `src/services/tickets.py`: toda a logica de negocio de chamados (criacao, filtros, maquina de estados, atribuicao), sem nenhuma dependencia de FastAPI.
- `src/routers/`: um modulo por recurso (`auth`, `users`, `categories`, `tickets`, `comments`); cada rota faz validacao de entrada (via Pydantic) e delega a logica para `services`.
- `src/deps.py`: dependencias reutilizaveis de autenticacao (`get_current_user`) e autorizacao (`require_roles`).
- `src/security.py`: hashing de senha (PBKDF2) e emissao/validacao de JWT.
- `src/exceptions.py` + handlers em `src/main.py`: excecoes de dominio convertidas em respostas HTTP em um unico lugar central.
- `alembic/`: migracoes de schema versionadas para PostgreSQL.

## Fluxo de uma Requisicao

```mermaid
sequenceDiagram
    participant C as Cliente
    participant R as Router
    participant D as Deps (auth/RBAC)
    participant S as Service
    participant M as Model/DB

    C->>R: PATCH /tickets/42/status {"status": "resolved"}
    R->>D: get_current_user(token)
    D-->>R: User autenticado
    R->>S: change_status(db, ticket, user, "resolved")
    S->>S: valida ALLOWED_TRANSITIONS
    S->>M: UPDATE tickets + INSERT ticket_events
    M-->>S: ticket atualizado
    S-->>R: Ticket
    R-->>C: 200 OK (TicketOut)
```

## Modelo de Dominio

- **User**: `id`, `email` (unico), `full_name`, `hashed_password`, `role` (`admin`/`agent`/`requester`), `is_active`, `created_at`.
- **Category**: `id`, `name` (unico), `description`.
- **Ticket**: `id`, `title`, `description`, `status`, `priority`, `category_id`, `requester_id`, `assignee_id` (opcional), `created_at`, `updated_at`, `resolved_at` (opcional).
- **Comment**: `id`, `ticket_id`, `author_id`, `body`, `created_at`.
- **TicketEvent**: `id`, `ticket_id`, `actor_id`, `event_type`, `from_value`, `to_value`, `created_at` -- trilha de auditoria gravada pela camada de servico a cada mudanca relevante.

Diagrama ER completo em [`ER.md`](ER.md).

## Maquina de Estados de um Chamado

```mermaid
stateDiagram-v2
    [*] --> open
    open --> in_progress
    open --> closed
    in_progress --> resolved
    in_progress --> open
    in_progress --> closed
    resolved --> closed
    resolved --> in_progress
    closed --> [*]
```

Transicoes fora desse grafo (por exemplo, `open` -> `resolved` diretamente) sao rejeitadas com `409 Conflict` pela camada de servico (`ALLOWED_TRANSITIONS` em `services/tickets.py`).

## Autorizacao (RBAC)

| Acao | admin | agent | requester |
|---|---|---|---|
| Criar chamado | sim | sim | sim |
| Ver/comentar em qualquer chamado | sim | sim | so os proprios |
| Atualizar campos do chamado | sim | sim | nao |
| Mudar status | sim | sim | so dos proprios |
| Atribuir chamado (a agente/admin) | sim | sim | nao |
| Gerenciar usuarios/categorias | sim | nao | nao |

## Seguranca

- **Hash de senha**: PBKDF2-HMAC-SHA256 (200.000 iteracoes, salt aleatorio de 16 bytes por usuario), implementado com a biblioteca padrao `hashlib`. A escolha deliberada de nao usar bcrypt/argon2 evita uma dependencia com extensao nativa, que pode falhar ao compilar em alguns ambientes de CI/containers minimos -- o trade-off e documentado aqui e no roadmap (migrar para argon2id e o proximo passo natural em produção real).
- **JWT**: assinado com `SECRET_KEY` (nunca no codigo-fonte, sempre via variavel de ambiente), validade curta configuravel (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **RBAC centralizado**: `require_roles(...)` e uma unica dependencia reutilizada em todas as rotas que precisam restringir por papel, em vez de checagens espalhadas.
- **Nenhum dado sensivel exposto**: `UserOut` nunca inclui `hashed_password`.

## Tecnologias

- **FastAPI**: validacao automatica, documentacao OpenAPI gratuita, assincrono por padrao.
- **SQLAlchemy 2.0**: ORM tipado, controle fino de queries (filtros, paginacao).
- **PostgreSQL 16**: banco relacional de producao.
- **Alembic**: migracoes de schema versionadas e reversiveis.
- **PyJWT**: biblioteca leve e pura em Python para JWT.
- **pytest + FastAPI TestClient**: testes de API ponta a ponta, rapidos e deterministicos (SQLite em memoria).
