# Contribuindo

1. Crie um fork e uma branch descritiva.
2. Instale as dependencias: `pip install -r requirements.txt`
3. Suba o Postgres local: `docker compose up -d db`
4. Rode as migracoes: `alembic upgrade head`
5. Rode `ruff check src tests` e `pytest`.
6. Abra um pull request com descricao do problema e da solucao.

Nunca envie um `.env` real, dumps de banco com dados reais de usuarios, nem chaves secretas.
