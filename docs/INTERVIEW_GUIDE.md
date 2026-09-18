# Guia de Entrevista — Helpdesk Ticket API

## 1. O que o projeto faz

Uma API REST de central de atendimento de TI (helpdesk): usuarios autenticados abrem chamados, agentes/administradores os atribuem e atualizam, com controle de acesso por papel, comentarios e uma trilha de auditoria completa.

## 2. Por que foi criado

Para demonstrar o "sistema completo" do portfolio -- autenticacao, autorizacao, persistencia relacional, migracoes, testes e Docker -- em vez de um CRUD isolado sem regra de negocio.

## 3. Arquitetura

Routers (HTTP) -> Services (regras de negocio) -> Models (SQLAlchemy) -> PostgreSQL. Excecoes de dominio sobem da camada de servico e sao convertidas em respostas HTTP por exception handlers centralizados em `main.py`.

## 4. Tecnologias principais

FastAPI, SQLAlchemy 2.0, PostgreSQL, Alembic, Pydantic v2, PyJWT, pytest, Docker/Docker Compose.

## 5. Decisoes tecnicas

- Camada de servico separada dos routers: regra de negocio testavel sem cliente HTTP.
- Maquina de estados explicita (`ALLOWED_TRANSITIONS`) em vez de aceitar qualquer valor de status.
- Exception handlers centralizados (`NotFoundError`/`ForbiddenError`/`ConflictError` -> HTTP) em vez de `try/except` repetido em cada rota.
- PBKDF2 em vez de bcrypt/argon2 para hashing de senha: evita dependencia com extensao nativa, mantendo o setup simples em qualquer ambiente de CI.
- Testes contra SQLite em memoria: suite rapida e deterministica, independente de um Postgres no ar.

## 6. Banco de dados

Cinco tabelas: `users`, `categories`, `tickets`, `comments`, `ticket_events` (auditoria). Chaves estrangeiras `requester_id`/`assignee_id` apontam duas vezes para `users`, exigindo `foreign_keys=` explicito nos relacionamentos SQLAlchemy. Migracoes versionadas com Alembic.

## 7. Seguranca

Senhas com hash PBKDF2-HMAC-SHA256 e salt aleatorio; autenticacao via JWT assinado com chave fora do codigo; autorizacao por papel centralizada em `require_roles`; solicitantes restritos aos proprios chamados; nenhum segredo versionado.

## 8. Problema mais dificil

Modelar duas relacoes diferentes entre `Ticket` e `User` (quem abriu vs. quem esta atendendo) sem o SQLAlchemy confundir qual chave estrangeira usar em cada `relationship()`.

## 9. Como foi resolvido

Cada `relationship()` recebe `foreign_keys=[...]` explicito (`requester_id` de um lado, `assignee_id` do outro), e o lado inverso em `User` usa `foreign_keys="Ticket.requester_id"`/`"Ticket.assignee_id"` como string, resolvida pelo SQLAlchemy apos todos os modelos serem importados.

## 10–11. 20 perguntas e respostas sugeridas

### 1. Por que a logica de negocio esta em `services/` e nao direto nas rotas?

Para poder testar regras como a maquina de estados chamando funcoes Python diretamente, sem montar uma requisicao HTTP -- e para reusar a mesma logica de outra interface no futuro (um worker, uma CLI) sem duplicar codigo.

### 2. Como funciona a autenticacao?

O cliente faz `POST /auth/login` com e-mail/senha; a API verifica o hash da senha e devolve um JWT assinado. Esse token vai no header `Authorization: Bearer <token>` de toda requisicao protegida, e `get_current_user` o decodifica para saber quem esta chamando.

### 3. Como o RBAC (controle por papel) e aplicado?

Via uma dependencia do FastAPI, `require_roles(Role.ADMIN, ...)`, usada em `dependencies=[...]` da rota ou como parametro `Depends(...)` -- se o papel do usuario atual nao estiver na lista, a API responde `403` antes de a logica da rota rodar.

### 4. O que aconteceria se dois agentes tentassem atribuir o mesmo chamado ao mesmo tempo?

No banco atual, a ultima escrita commitada vence (sem lock explicito); em produção real, isso seria resolvido com uma transacao `SELECT ... FOR UPDATE` ou um campo de versao otimista (`updated_at`/`version`) verificado antes do `UPDATE`.

### 5. Por que `Ticket` tem duas relacoes distintas com `User`?

Porque um chamado tem um solicitante (`requester_id`) e, opcionalmente, um responsavel (`assignee_id`) -- duas chaves estrangeiras diferentes para a mesma tabela, cada uma com seu proprio `relationship()`.

### 6. Como voce testaria a API sem depender de um Postgres real?

Sobrescrevendo a dependencia `get_db` do FastAPI (`app.dependency_overrides`) para devolver uma sessao ligada a um SQLite em memoria criado no inicio de cada teste -- e o que `tests/conftest.py` faz.

### 7. O que a trilha de auditoria (`ticket_events`) registra?

Cada mudanca relevante de um chamado (criacao, mudanca de status, atribuicao), com quem fez, o valor anterior, o novo valor e quando -- permite reconstruir o historico completo de um chamado.

### 8. Por que usar PBKDF2 em vez de bcrypt?

Para evitar uma dependencia com extensao nativa (bcrypt/argon2 exigem compilacao), que pode falhar em alguns ambientes de container minimos ou CI restrito. PBKDF2-HMAC-SHA256 com iteracoes suficientes e aceito pelo OWASP; migrar para argon2id fica documentado no roadmap.

### 9. Como a paginacao funciona?

Query params `page`/`page_size`; o service calcula `OFFSET`/`LIMIT` a partir deles e retorna tambem o `total` de itens, para o cliente montar a UI de paginas.

### 10. Um solicitante pode ver os chamados de outro solicitante?

Nao -- `ensure_can_view` levanta `ForbiddenError` (convertido em `403`) se o usuario for `requester` e o chamado nao for dele; agentes/admins veem todos.

### 11. O que acontece se eu tentar mudar o status de `closed` para `open`?

A API responde `409 Conflict`: `closed` e terminal na maquina de estados (`ALLOWED_TRANSITIONS`), entao nenhuma transicao sai dele por essa rota.

### 12. Como o Alembic sabe o que mudou no schema?

Ele compara o `metadata` dos modelos SQLAlchemy com o estado atual do banco (via `alembic revision --autogenerate`) e gera um arquivo de migracao com o `upgrade()`/`downgrade()` necessarios; a migracao inicial deste projeto foi escrita manualmente para descrever o schema completo.

### 13. Por que a validade do JWT e curta e configuravel?

Para limitar o dano se um token for roubado -- `ACCESS_TOKEN_EXPIRE_MINUTES` controla isso, e o roadmap prevê refresh tokens para renovar sem exigir login de novo com tanta frequencia.

### 14. Como voce evita expor a senha (ou o hash) na API?

O esquema de saida (`UserOut`) simplesmente nao declara o campo `hashed_password` -- o Pydantic serializa so os campos declarados no esquema, nunca o objeto ORM inteiro.

### 15. O que `db.flush()` faz em `create_ticket`, antes do `commit()`?

Envia o `INSERT` do ticket para o banco (dentro da transacao aberta) sem finaliza-la, o que preenche o `ticket.id` gerado -- necessario para gravar o `TicketEvent` que referencia esse id, antes do `commit()` final.

### 16. Como voce adicionaria SLA (prazo de atendimento) ao modelo?

Uma tabela `sla_policies` (prazo por prioridade/categoria) e um campo calculado ou um job periodico que compara `created_at`/`priority` com a politica, marcando chamados em risco -- descrito no roadmap.

### 17. Por que o Docker Compose roda `alembic upgrade head` antes do `uvicorn`?

Para garantir que o schema do banco esteja atualizado antes da API aceitar requisicoes -- evita o cenario classico de "a API subiu mas a tabela nova ainda nao existe".

### 18. Como voce protegeria contra um usuario mandar 10.000 chamados por segundo?

Um rate limiter (por IP ou por usuario autenticado), fora do escopo atual, mas natural de adicionar como middleware do FastAPI ou no proxy reverso na frente da API -- listado no roadmap.

### 19. O que aconteceria se o `SECRET_KEY` fosse vazado?

Qualquer um poderia forjar tokens JWT validos para qualquer usuario; por isso ele vem de variavel de ambiente (nunca commitado) e a mitigacao real seria rotacionar a chave e invalidar tokens antigos (o que exigiria uma lista de revogacao, hoje fora do escopo).

### 20. Como voce estenderia a API para anexos em chamados (upload de arquivo)?

Um novo endpoint `POST /tickets/{id}/attachments` que recebe multipart/form-data, salva o arquivo em um object storage (S3-compatible) e grava so a referencia (chave/URL) no banco -- nunca o binario direto na tabela.

## 12. Alteracoes de live-coding que um entrevistador pode pedir

- Adicionar um endpoint `GET /tickets/{id}/events` para expor a trilha de auditoria.
- Implementar reabertura de chamados fechados, restrita a admin, com log do motivo.
- Adicionar um filtro de busca textual (`search=`) por titulo/descricao do chamado.
- Escrever um teste que garanta que um agente nao pode se auto-atribuir um chamado de prioridade `urgent` sem estar `is_active`.
- Adicionar um campo `version` para lock otimista e simular uma atualizacao concorrente em teste.
