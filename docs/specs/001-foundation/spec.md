# SPEC 01 — Fundação

> Status: **APROVADA** (2026-10-31) · `/health` degradado = HTTP 503
> Sessão: 01 — Fundação · Conceito: Docker, FastAPI e Qdrant

## Objetivo

Entregar a infraestrutura mínima do RAG Lab: uma aplicação FastAPI que sobe
localmente, um Qdrant rodando via Docker Compose (acessível apenas em
`127.0.0.1`), e um endpoint `GET /health` que reporta a saúde da própria API e
da sua dependência (Qdrant). Nada de PDF, embeddings ou busca ainda.

## Requisitos

### R1 — Projeto Python
- Projeto empacotado com `pyproject.toml` (Python 3.12).
- Dependências desta sessão: `fastapi`, `uvicorn`, `qdrant-client`, `pydantic-settings`.
- Dependências de teste: `pytest`, `httpx` (para o `TestClient`).
- Configuração via variáveis de ambiente, com `.env.example` versionado e `.env` ignorado.

### R2 — Qdrant via Docker Compose
- `compose.yaml` sobe o Qdrant (imagem oficial `qdrant/qdrant`).
- Portas vinculadas a `127.0.0.1` (ex.: `127.0.0.1:6333:6333`), **nunca** `0.0.0.0`.
- Volume local nomeado para persistência; o diretório de dados fica fora do Git.

### R3 — Aplicação FastAPI
- `app/main.py` cria a aplicação FastAPI.
- `app/config.py` lê `QDRANT_URL` (default `http://127.0.0.1:6333`) via `pydantic-settings`.

### R4 — Endpoint `GET /health`
- Responde JSON com o formato:
  ```json
  { "status": "ok", "dependencies": { "qdrant": "ok" } }
  ```
- Verifica a conectividade real com o Qdrant (ex.: chamada leve ao cliente).
- Se o Qdrant estiver indisponível:
  - `status` geral vira `"degraded"`;
  - `dependencies.qdrant` vira `"unavailable"`;
  - **a API não quebra** (sem 500 não tratado) e responde HTTP **503**.
- Quando tudo ok, responde HTTP **200**.

### R5 — Privacidade e Git
- `.gitignore` cobre: `data/private/`, `.env`, volumes locais do Qdrant, caches
  (`__pycache__/`, `.pytest_cache/`) e artefatos intermediários.
- Nenhum dado real ou derivado é commitado nesta sessão.
- Nenhuma chamada a serviço externo de inferência (tudo local).

### R6 — Documentação operacional
- README (ou um `docs/runbook` curto) ganha os comandos exatos para subir, validar e derrubar.

## Critérios de aceite

Cada item deve ser **demonstrável** por comando:

- [ ] **CA1** — `docker compose up -d` sobe o Qdrant e o dashboard abre em `http://127.0.0.1:6333/dashboard`.
- [ ] **CA2** — Com Qdrant no ar, `GET /health` retorna **HTTP 200** e
      `{"status":"ok","dependencies":{"qdrant":"ok"}}`.
- [ ] **CA3** — Com o Qdrant parado, `GET /health` retorna **HTTP 503** e
      `{"status":"degraded","dependencies":{"qdrant":"unavailable"}}`, **sem stacktrace/500**.
- [ ] **CA4** — `pytest` passa: um teste cobre o caminho feliz (CA2) e outro o
      degradado (CA3), ambos com o cliente Qdrant mockado — sem exigir contêiner no ar.
- [ ] **CA5** — `docker compose config` mostra a porta vinculada a `127.0.0.1`.
- [ ] **CA6** — `git status`/`git check-ignore` confirmam que `.env`, `data/private/`
      e os volumes não entram no versionamento.

## Fora do escopo

- Qualquer leitura de PDF, chunking, embeddings, indexação, busca ou geração.
- Endpoints `/documents/*`, `/search`, `/ask`.
- Autenticação, HTTPS, deploy remoto, observabilidade avançada.
- OCR, LangChain, agentes, MCP, interface web.

## Experimentos propostos (executar após a implementação aprovada)

1. **Falha de dependência:** `docker compose stop` no Qdrant e chamar `/health`;
   observar a transição `ok → degraded` e o HTTP 503. Religar e ver voltar a `ok`.
2. **Timeout vs. indisponível:** reduzir o timeout do cliente Qdrant e simular
   lentidão (ex.: `docker compose pause`); comparar o comportamento de "parado"
   (recusa de conexão) com "lento" (timeout) no corpo da resposta de `/health`.
