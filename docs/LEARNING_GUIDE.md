# Guia de Aprendizado do Helpdesk Ticket API

## Introducao

Este guia explica, em linguagem simples, como a API de helpdesk funciona por dentro.

## Conceitos Basicos

1. **API REST**: um conjunto de URLs (`/tickets`, `/users`...) que respondem a verbos HTTP (`GET`, `POST`, `PATCH`) com JSON.
2. **JWT (JSON Web Token)**: um "cracha digital" assinado que a API emite no login e que o cliente reenvia em cada requisicao para provar quem e, sem precisar mandar a senha de novo.
3. **RBAC (controle de acesso por papel)**: em vez de checar usuario por usuario, cada conta tem um papel (`admin`, `agent`, `requester`) e as regras sao escritas em termos de papel.
4. **ORM (SQLAlchemy)**: em vez de escrever SQL na mao para cada operacao, descrevemos as tabelas como classes Python e o ORM traduz `db.query(...)` em SQL.
5. **Migracao (Alembic)**: um "changelog" versionado do schema do banco -- cada mudanca de estrutura (nova coluna, nova tabela) e um arquivo que pode ser aplicado ou revertido.
6. **Maquina de estados**: uma regra explicita de quais mudancas de status sao permitidas (por exemplo, um chamado fechado nao pode "voltar" para aberto sem passar por uma acao explicita).

## Como Funciona

1. **Registro/login** (`src/routers/auth.py`): cria um usuario com senha "hasheada" (nunca em texto puro) e, no login, devolve um JWT.
2. **Autenticacao** (`src/deps.py`): toda rota protegida depende de `get_current_user`, que decodifica o JWT do header `Authorization` e busca o usuario no banco.
3. **Autorizacao** (`src/deps.py` + `require_roles`): algumas rotas exigem um papel especifico (por exemplo, só admin pode listar todos os usuarios).
4. **Regra de negocio** (`src/services/tickets.py`): a criacao, mudanca de status e atribuicao de chamados vivem aqui, separadas do codigo HTTP -- por isso podem ser testadas diretamente, sem precisar de um cliente HTTP.
5. **Persistencia** (`src/models/`): as classes SQLAlchemy descrevem as tabelas; o Alembic aplica essas definicoes no banco real via migracoes.

## Passo a Passo (rodando localmente)

1. **Instale o Python 3.10+ e o Docker**
2. **Clone o repositorio**
3. **Copie a configuracao**: `cp .env.example .env`
4. **Suba tudo com Docker**: `docker compose up -d`
5. **Veja a documentacao interativa**: abra `http://localhost:8000/docs` no navegador
6. **Popule dados de teste**: `python scripts/seed.py`
7. **Rode os testes**: `pytest`

## Por que separar "services" de "routers"?

Se a regra "um chamado resolvido pode voltar para em andamento, mas nao pode ir direto para aberto" estivesse escrita dentro da funcao da rota, testa-la exigiria simular uma requisicao HTTP completa. Colocando essa regra em `services/tickets.py`, o teste chama a funcao Python diretamente com objetos simples -- mais rapido de escrever, mais rapido de rodar, e mais facil de explicar numa entrevista.

## Recursos Adicionais

- **Documentacao interativa**: `/docs` (Swagger UI) com o servidor rodando.
- **Documentacao**: `docs/ARCHITECTURE.md`, `docs/ER.md`.
- **Testes**: `pytest` para ver exemplos de uso de cada rota.
- **Contribuicao**: leia `CONTRIBUTING.md`.
