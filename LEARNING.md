# LEARNING — RAG Lab

Registro de aprendizados por sessão. Uma entrada por sessão: o que aprendi,
o que experimentei e as dúvidas que ficaram.

---

## Sessão 01 — Fundação (2026-10-31)

**Conceito:** montar a base reprodutível (Docker + FastAPI + Qdrant) e um
`GET /health` que verifica não só a API, mas também a **dependência** (Qdrant).

### O que aprendi
- **Health check de dependência:** `/health` não diz só "a API está de pé" — ele
  tenta falar com o Qdrant (`get_collections()`) e reporta o estado da dependência.
  Tudo ok → HTTP **200** `{"status":"ok","dependencies":{"qdrant":"ok"}}`;
  Qdrant fora → HTTP **503** `{"status":"degraded",...}`, **sem 500/stacktrace**.
- **Degradação elegante:** a função `ping()` captura qualquer exceção e devolve
  um booleano, então o endpoint sempre responde um JSON controlado.
- **App no host, Qdrant no Docker:** só o Qdrant sobe via Compose
  (`docker compose up -d`); a API roda no host com `uvicorn app.main:app --reload`.
  Vantagem no lab: logs diretos e recarga automática ao editar.
- **Cadeia de importação no boot:** `main.py` → `qdrant_store.py` → `config.py`
  (lê `.env`/variáveis uma vez). A conexão com o Qdrant só acontece **sob demanda**,
  na chamada a `/health` — por isso a API sobe mesmo com o Qdrant fora.
- **Portas do Qdrant:** **6333** = HTTP/REST + dashboard (abre no navegador);
  **6334** = gRPC (binário; dá `ERR_INVALID_HTTP_RESPONSE` no navegador — é esperado).
- **Privacidade por padrão:** portas presas a `127.0.0.1`; `.gitignore` mantém
  `.env`, `data/private/`, `data/qdrant_storage/` e `.venv/` fora do Git
  (confirmado com `git check-ignore`).
- **Testes sem infraestrutura:** com `monkeypatch` no `ping`, o `pytest` cobre
  os caminhos feliz e degradado sem precisar de Docker no ar nem de dados reais.

### Experimentos realizados
1. **Falha de dependência:** `docker compose stop qdrant` → `/health` passou a
   **503 degraded**; `docker compose start qdrant` → voltou a **200 ok**. ✅
2. **Parado vs. lento:** comparado o comportamento de "recusa rápida" (stop) com
   "timeout" (pause), ajustando `QDRANT_TIMEOUT`. ✅

### Critérios de aceite
Todos atendidos (CA1–CA6). Ver `docs/specs/001-foundation/spec.md`.

### Dúvidas / pontos em aberto
- Alinhar o gerenciador de dependências: README documenta `pip`, mas há um
  `uv.lock` no repo. Decidir entre `pip` e `uv`.
- Aviso `StarletteDeprecationWarning` (httpx/TestClient) nos testes — inofensivo
  por ora; revisitar se evoluir.

### Decisões
- **Manter a porta 6334 (gRPC) exposta** no Compose, mesmo sem uso agora —
  deixa o caminho pronto para o cliente gRPC do Qdrant (útil em ingestão em lote
  nas próximas sessões). Acesso binário; não abrir no navegador.

---

<!-- Próxima: Sessão 02 — Leitura dos autos (extração de PDF por página com PyMuPDF). -->
