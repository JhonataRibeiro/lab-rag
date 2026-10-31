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
- Aviso `StarletteDeprecationWarning` (httpx/TestClient) nos testes — inofensivo
  por ora; revisitar se evoluir.

### Decisões
- **Manter a porta 6334 (gRPC) exposta** no Compose, mesmo sem uso agora —
  deixa o caminho pronto para o cliente gRPC do Qdrant (útil em ingestão em lote
  nas próximas sessões). Acesso binário; não abrir no navegador.
- **Gerenciador de dependências: `uv`** (há `uv.lock` no repo). Comandos do lab
  usam `uv sync --extra test` e `uv run <cmd>`.

---

## Sessão 02 — Leitura dos autos (2026-10-31)

**Conceito:** extrair o texto de um PDF judicial **página por página** com
PyMuPDF, preservando `page_number` e sinalizando páginas que podem precisar de OCR.

### O que aprendi
- **Extração ≠ OCR:** `page.get_text()` lê a **camada de texto já codificada** no
  PDF (o que dá para selecionar/copiar). Não "lê" imagens. Uma página escaneada é
  pixels, não caracteres → retorna texto vazio.
- **A página é o eixo do pipeline:** preservar `page_number` (1-based) desde a
  extração é o que torna as citações do RAG verificáveis lá na frente.
- **Instrumentar em vez de adivinhar:** em vez de um limite mínimo de caracteres
  (arbitrário e falho), medimos sinais objetivos — `char_count` e `image_count` —
  e derivamos o status.
- **4 status** (de dois booleanos: tem_texto = char_count>0, tem_imagem = image_count>0):
  - `text` (texto, sem imagem) · `needs_ocr` (imagem, sem texto) ·
    `mixed` (texto + imagem → candidata a OCR) · `empty` (nada).
- **`mixed` é alerta, não veredito:** sem rodar OCR não dá para afirmar se a
  imagem carrega conteúdo relevante ou é só logo/carimbo. Surgiu de uma objeção
  real: página com texto digital + anexo escaneado passaria batida num modelo binário.
- **`get_text()` tem vários modos** (`plain`, `blocks`, `words`, `dict`) — usamos
  `plain`; os outros preservam estrutura/coordenadas e vão importar no chunking.
- **PyMuPDF: usar `import pymupdf`**, não `import fitz` (deprecado).

### Experimentos realizados
1. **Rodar sobre PDF real:** CLI gerou o JSON em `data/private/`; `summary` e as
   páginas por status conferem com os autos. ✅
2. (Proposto) Área de imagem como sinal extra para distinguir logo de documento
   escaneado — avaliado como trade-off, não incorporado à lógica.

### Critérios de aceite
Atendidos (CA1–CA8). Ver `docs/specs/002-pdf-extraction/spec.md`.
Validação por `pytest`: 7 testes (PDF fictício cobrindo os 4 status) — todos passam.

### Dúvidas / pontos em aberto
- Formatação "suja" do texto extraído (quebras de linha, ordem de colunas) vai
  afetar o chunking da Sessão 03 — decidir se cortar por caractere ou respeitar blocos.
- `pymupdf4llm` apareceu no ambiente via `uv sync` sem ter sido declarado por nós
  no `pyproject.toml` — investigar a origem e se deve permanecer.

---

<!-- Próxima: Sessão 03 — Chunking (segmentação com overlap, preservando documento e página). -->
