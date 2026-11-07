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

## Sessão 03 — Chunking (2026-10-31)

**Conceito:** quebrar o texto por página em **chunks** menores (unidade que será
indexada e recuperada), com `chunk_size` e `overlap` configuráveis.

### O que aprendi
- **Por que chunkar:** uma página inteira vira um vetor "borrado" — o trecho
  relevante se dilui no meio do resto. Chunks menores = recuperação mais precisa.
- **`overlap` costura os pedaços:** sem sobreposição, uma frase cortada no limite
  do chunk some da busca. O overlap repete alguns caracteres entre vizinhos.
- **Chunk não cruza página (regra inegociável):** o chunking é feito por página,
  então todo chunk tem um `page_number` único e o `text` é substring daquela
  página. É isso que mantém a citação "está na página X" verificável.
  Trade-off: um parágrafo que atravessa a quebra de página não é costurado.
- **IDs determinísticos** (`<doc>-p<página>-c<índice>`): mesma entrada → mesmos
  IDs; base para a reindexação idempotente da Sessão 05.
- **Corte "duro" por caractere** no MVP (pode partir palavras). Alternativa (snap
  em fronteira de palavra) ficou registrada no README com **como medir**
  (taxa de quebra de palavra + Recall@K).
- **Qualidade de chunk só se mede no retrieval:** chunk é meio, não fim. "300 vs
  500 vs 800" só tem resposta objetiva quando há busca (Sessões 06/07) e métrica
  (Recall@K, Sessão 10). Por isso avançamos sem um teste de "qualidade" aqui — o
  que dava para garantir agora (limites, integridade, rastreabilidade, IDs) está
  coberto por testes automatizados.

### Processo (SDD)
- Introduzimos a camada **PLANO** (`plan.md`): design curto + tarefas mapeadas a
  critérios de aceite e testes, aprovada entre a SPEC e o código. A SPEC volta a
  ser "requisitos + aceite"; o plano carrega o "como".

### Experimentos
- Propostos (a fazer no retrieval): tamanho do chunk (300/500/800) e efeito do
  overlap (0/50/100). Adiados por dependerem de busca para serem medidos.

### Critérios de aceite
Atendidos (CA1–CA8). Validação por `pytest`: 9 testes do chunker — todos passam
(suíte total: 16).

### Dúvidas / pontos em aberto
- Tipagem frouxa: `dict` genérico em vez de um `TypedDict` para a estrutura da
  Sessão 02; e não há checador de tipos (mypy/pyright) rodando.
- Saída de nome fixo (`<doc>.chunks.json`) sobrescreve a cada rodada — se for
  comparar tamanhos lado a lado, falta uma opção `--out`.

---

## Sessão 04 — Embeddings

### Conceito
- **Embedding = texto → vetor** num espaço onde proximidade ≈ semelhança de
  sentido. Usamos **FastEmbed** (ONNX em CPU, sem PyTorch) com o MiniLM
  multilíngue (384 dims) do ADR 0002 — leve, local, sem prefixos de query/passagem.
- **Cosseno** mede o ângulo entre dois vetores (ignora o módulo): 1.0 = mesmo
  sentido, 0.0 = ortogonal. É a mesma noção da distância Cosine que o Qdrant usará.

### O achado da sessão (o que a prática ensinou)
- **A premissa do ADR estava errada:** eu assumi "vetores normalizados", mas o
  teste `test_normalized` falhou — no FastEmbed este modelo faz mean-pooling
  **sem** normalização L2 (normas observadas ~3.1, 3.6, 5.1). SDD funcionou: o
  critério de aceite (CA3) pegou a suposição falsa antes de virar dívida.
- **Decisão:** normalizar L2 explicitamente em `embed_texts`. Como a busca Cosine
  do Qdrant normaliza de novo, a recuperação funcionaria mesmo sem isso — mas
  normalizar deixa a propriedade explícita e os vetores comparáveis. ADR 0002 e
  README registram a correção.

### Processo (SDD)
- Separar **teste puro** (`cosine_similarity`, offline) do **teste do modelo**
  (marker `@pytest.mark.model`, baixa o cache) permite rodar `-m "not model"`
  offline/rápido e isolar o que depende de rede.

### Critérios de aceite
Atendidos (CA1–CA8) por `pytest`: 7 testes do embedder (2 rápidos + 5 do modelo);
suíte total: **23 testes, todos passam**.

### Dúvidas / pontos em aberto
- Determinismo é "dentro de tolerância" (ONNX/float): comparamos com `abs_tol=1e-6`.
- A dimensão 384 fica "gravada em pedra" para a coleção do Qdrant (Sessão 05):
  trocar de modelo depois exige reindexar.

---

<!-- Próxima: Sessão 05 — Indexação no Qdrant (coleção 384d, distância Cosine). -->
