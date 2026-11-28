# Helpdesk Ticket API

## Problema

Times internos de TI precisam abrir, priorizar, atribuir e resolver chamados (tickets) com controle de quem pode ver e alterar o que. Esta API modela esse fluxo de central de atendimento (helpdesk) com autenticacao, autorizacao por papel (RBAC), historico de auditoria e uma maquina de estados explicita para o ciclo de vida de um chamado.

## Funcionalidades

- Autenticacao via JWT (registro e login)
- Autorizacao baseada em papel (RBAC): `admin`, `agent`, `requester`
- CRUD de chamados com filtros (status, prioridade, categoria, responsavel) e paginacao
- Maquina de estados de status (`open -> in_progress -> resolved -> closed`, com validacao de transicoes)
- Atribuicao de chamados a agentes/administradores
- Comentarios em chamados
- Trilha de auditoria (`ticket_events`): quem fez o que e quando
- Migracoes de banco com Alembic
- Documentacao automatica da API (Swagger/OpenAPI)
- Suite de testes automatizados (FastAPI TestClient + SQLite em memoria, sem depender de rede)
- Docker Compose com PostgreSQL 16 e a API

## Arquitetura

```mermaid
flowchart TD
    Client[Cliente HTTP] --> Routers[routers/*]
    Routers --> Deps[deps.py - auth/RBAC]
    Routers --> Services[services/tickets.py]
    Services --> Models[models/* - SQLAlchemy]
    Models --> DB[(PostgreSQL)]
    Routers --> Handlers[main.py - exception handlers]
```

Camadas: **routers** (HTTP/validacao de entrada) -> **services** (regras de negocio, maquina de estados) -> **models** (ORM) -> **banco**. Erros de dominio (`NotFoundError`, `ForbiddenError`, `ConflictError`) sobem da camada de servico e sao convertidos em respostas HTTP por handlers centralizados em `main.py`, em vez de `try/except` repetido em cada rota. Detalhamento completo em [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Tecnologias

- **FastAPI**: framework assincrono com validacao automatica via Pydantic e documentacao OpenAPI gerada de graca.
- **SQLAlchemy 2.0** (estilo declarativo tipado): ORM maduro, com controle fino sobre queries (filtros, paginacao, joins).
- **PostgreSQL 16**: banco relacional de producao (via Docker Compose).
- **Alembic**: migracoes de schema versionadas, em vez de `create_all` em produção.
- **Pydantic v2**: validacao de entrada/saida e serializacao dos esquemas da API.
- **PyJWT**: emissao/validacao de tokens de acesso, sem dependencias nativas pesadas.
- **PBKDF2-HMAC-SHA256** (`hashlib`, biblioteca padrao): hashing de senha sem exigir extensao nativa (ver `docs/ARCHITECTURE.md` para a discussao do trade-off vs. bcrypt/argon2).
- **pytest + httpx (via `TestClient`)**: testes de API ponta a ponta contra SQLite em memoria.

## Instalacao

### Com Docker (recomendado)

```bash
git clone https://github.com/lcsmqt/helpdesk-ticket-api.git
cd helpdesk-ticket-api
cp .env.example .env
docker compose up -d
curl http://localhost:8000/health
```

O `docker compose up` sobe o PostgreSQL, aplica `alembic upgrade head` automaticamente e inicia a API em `http://localhost:8000` (documentacao interativa em `/docs`).

### Localmente, sem Docker

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edite .env: use SQLite (`DATABASE_URL=sqlite:///./helpdesk.db`) e
# `AUTO_CREATE_TABLES=true` para nao precisar de um Postgres local, ou
# aponte para um Postgres real e rode `alembic upgrade head`.
uvicorn src.main:app --reload
```

## Configuracao

Variaveis de ambiente (`.env`, veja `.env.example`):

| Variavel | Descricao | Padrao |
|----------|-----------|--------|
| `DATABASE_URL` | URL de conexao SQLAlchemy | `postgresql+psycopg2://helpdesk:helpdesk@localhost:5432/helpdesk` |
| `SECRET_KEY` | Chave usada para assinar os JWTs | *(defina uma propria!)* |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token de acesso | `60` |
| `AUTO_CREATE_TABLES` | Cria tabelas automaticamente ao iniciar (so para dev sem Docker) | `false` |
| `LOG_LEVEL` | Nivel de log | `INFO` |

Popule dados de demonstracao com `python scripts/seed.py` (cria um admin, um agente e um solicitante).

## Uso

```bash
# Registrar um usuario (sempre criado como 'requester')
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "full_name": "Usuario Teste", "password": "senha-forte-123"}'

# Login (retorna um token JWT)
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "senha-forte-123"}'

# Abrir um chamado (Authorization: Bearer <token>)
curl -X POST http://localhost:8000/tickets \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"title": "VPN fora do ar", "description": "Nao conecto desde ontem", "category_id": 1}'

# Listar chamados com filtro e paginacao
curl "http://localhost:8000/tickets?status=open&page=1&page_size=10" \
  -H "Authorization: Bearer <token>"
```

## Documentacao da API

Com o servidor rodando, a documentacao interativa (Swagger UI) fica em `http://localhost:8000/docs`, e o esquema OpenAPI cru em `http://localhost:8000/openapi.json` -- ambos gerados automaticamente pelo FastAPI a partir dos esquemas Pydantic e das rotas.

## Banco de Dados

Cinco tabelas: `users`, `categories`, `tickets`, `comments` e `ticket_events` (auditoria). Diagrama ER completo em [`docs/ER.md`](docs/ER.md); explicacao tabela a tabela em [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Migracoes versionadas em `alembic/versions/`.

## Seguranca

- Senhas nunca armazenadas em texto puro: hash PBKDF2-HMAC-SHA256 com salt aleatorio por usuario.
- Autenticacao via JWT assinado (`SECRET_KEY` fora do codigo, via variavel de ambiente).
- Autorizacao por papel (RBAC) aplicada nas dependencias do FastAPI (`require_roles`), nao espalhada pelo codigo de negocio.
- Solicitantes so veem/comentam os proprios chamados; agentes/admins veem todos.
- Nenhum segredo versionado (`.env` no `.gitignore`, apenas `.env.example` no repositorio).

## Testes

```bash
pytest
```

Toda a suite usa `TestClient` do FastAPI contra um banco SQLite em memoria isolado por teste -- nenhum teste depende de um Postgres no ar, então a suite roda igual localmente e no CI.

## Estrutura do Projeto

```
helpdesk-ticket-api/
├── src/
│   ├── models/       # SQLAlchemy: User, Category, Ticket, Comment, TicketEvent
│   ├── schemas/      # Pydantic: validacao de entrada/saida
│   ├── routers/      # Rotas HTTP (auth, users, categories, tickets, comments)
│   ├── services/      # Regras de negocio (maquina de estados, permissoes)
│   ├── config.py      # Configuracao via variaveis de ambiente
│   ├── database.py    # Engine/sessao/Base do SQLAlchemy
│   ├── security.py    # Hash de senha e JWT
│   ├── deps.py         # Dependencias de autenticacao/RBAC
│   ├── exceptions.py   # Excecoes de dominio
│   └── main.py          # App FastAPI, routers e exception handlers
├── alembic/            # Migracoes de schema versionadas
├── tests/              # Testes automatizados (pytest + TestClient)
├── docs/                # Arquitetura, ER, guias de entrevista/aprendizado
├── scripts/seed.py      # Dados de demonstracao
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── LICENSE
├── CONTRIBUTING.md
├── requirements.txt
├── pyproject.toml
├── alembic.ini
└── README.md
```

## Roadmap

- Refresh tokens e revogacao de sessao.
- Migrar o hash de senha de PBKDF2 para argon2id.
- Anexos em chamados e comentarios.
- Fila de SLA com notificacao automatica quando o prazo se aproxima.
- Endpoint administrativo de reabertura de chamados fechados.

## Licoes Aprendidas

- Separar regras de negocio (services) do transporte HTTP (routers) torna a logica testavel sem subir um servidor.
- Modelar a maquina de estados de status explicitamente (`ALLOWED_TRANSITIONS`) evita que o status de um chamado va para qualquer valor arbitrario.
- Centralizar exception handlers evita repetir `try/except` em toda rota e mantem o mapeamento erro-de-dominio -> HTTP em um unico lugar.
- Testar com SQLite em memoria mantém a suite rapida e deterministica, mesmo com Postgres real em produção.

## Autor

Lucas Mesquita - [GitHub](https://github.com/lcsmqt)

## Últimas atualizações

<!-- UPDATES:START -->
- `2026-11-28` — fix: script de atualização do README e branches do workflow
- `2026-11-28` — docs: README completo e atualização automática das últimas mudanças
- `2026-09-18` — Primeiro commit: API REST de gestao de chamados (helpdesk)
<!-- UPDATES:END -->

_Esta lista é atualizada automaticamente a cada push na branch principal._
