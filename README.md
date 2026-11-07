# RAG Lab — Processo Judicial

Laboratório educacional para construir, do zero, os fundamentos de um pipeline de
**Retrieval-Augmented Generation (RAG)**. O caso de uso é consultar um **processo
judicial em PDF** em linguagem natural e receber respostas fundamentadas em trechos
e páginas dos autos. O foco é **entender cada componente** (extração, chunking,
embeddings, busca vetorial, geração) sem esconder nada atrás de frameworks.

- **Stack atual (em uso):** Python 3.12 · FastAPI · Qdrant (Docker) · PyMuPDF · FastEmbed · pytest · uv
- **Stack planejada:** Ollama (LLM local)
- **Estado:** em desenvolvimento — ingestão (extração + chunking) e geração de embeddings locais prontas. Indexação, busca e geração ainda não implementadas.

> As respostas, quando existirem, representarão o **conteúdo do PDF importado** —
> não a situação atual no tribunal. Este laboratório não substitui orientação jurídica.

---

## Visão geral

Um sistema RAG responde perguntas recuperando trechos relevantes de uma base e
usando-os como contexto para um LLM. Aqui isso é construído componente a
componente, cada um com especificação, testes e um registro do que foi aprendido.

Dois princípios guiam o projeto:

- **Rastreabilidade:** todo chunk carrega `document_id` e `page_number`, para que
  qualquer resposta futura possa ser verificada na página de origem.
- **Privacidade por padrão:** o processamento é local. PDFs reais, textos extraídos
  e dados vetoriais ficam fora do Git; nenhum conteúdo dos autos é enviado a
  serviços externos (embeddings e LLM rodam na máquina).

## Arquitetura

Pipeline-alvo. Em verde o que já está implementado; em amarelo o que é planejado.

```mermaid
flowchart LR
  PDF[PDF judicial local] --> EX[Extração por página]
  EX --> CH[Chunking + metadados]
  CH --> EM[Embeddings locais]
  EM --> Q[(Qdrant)]
  ASK[Pergunta] --> QE[Embedding da pergunta]
  QE --> Q
  Q --> R[Top-K: trechos + páginas]
  R --> PR[Prompt com evidências]
  ASK --> PR
  PR --> LLM[LLM local]
  LLM --> ANS[Resposta com citações]

  classDef done fill:#d3f9d8,stroke:#2b8a3e,color:#000;
  classDef todo fill:#fff3bf,stroke:#e67700,color:#000;
  class PDF,EX,CH,EM,QE done;
  class Q,ASK,R,PR,LLM,ANS todo;
```

A geração de embeddings locais já funciona (texto → vetor, tanto dos chunks
quanto da pergunta). O Qdrant já sobe via Docker e é checado pelo `/health`, mas
os vetores **ainda não são persistidos nem consultados** — isso é a Sessão 05.

## Estado atual

Fonte de verdade: o código em `app/` e os testes em `tests/` (23 testes passando).

| # | Sessão | Entregável | Estado |
|---|---|---|---|
| 01 | Fundação | `GET /health` + Qdrant via Docker | ✅ Implementado |
| 02 | Leitura dos autos | Extração de PDF por página (`app/ingestion/pdf_reader.py`) | ✅ Implementado |
| 03 | Chunking | Chunks com metadados e IDs estáveis (`app/ingestion/chunker.py`) | ✅ Implementado |
| 04 | Embeddings | Texto → vetor local (`app/embeddings/embedder.py`) | ✅ Implementado |
| 05 | Indexação | Chunks persistidos no Qdrant | ⬜ Próxima |
| 06 | Retrieval | Busca semântica (`POST /search`) | ⬜ Planejado |
| 07 | Experimentos de busca | Comparar `top_k` e chunking | ⬜ Planejado |
| 08 | Geração | Prompt + LLM local (Ollama) | ⬜ Planejado |
| 09 | RAG completo | `POST /ask` com fontes e páginas | ⬜ Planejado |
| 10 | Avaliação | Dataset e métricas (`Recall@K`) | ⬜ Planejado |

**Endpoints:** apenas `GET /health` existe hoje. `/documents`, `/search` e `/ask`
são alvo das próximas sessões.

## Quickstart

### Pré-requisitos
- Docker + Docker Compose
- Python 3.12
- [uv](https://docs.astral.sh/uv/)

### 1. Ambiente
```bash
uv sync --extra test    # cria o .venv e instala deps (app + testes) a partir do uv.lock
cp .env.example .env     # ajuste se necessário
```
> Os comandos usam `uv run <cmd>`, que executa no ambiente do projeto sem ativar o venv.

### 2. Qdrant (dependência, via Docker)
```bash
docker compose up -d
```
- Dashboard: http://127.0.0.1:6333/dashboard · Healthz: `curl http://127.0.0.1:6333/healthz`
- A porta **6334** é gRPC (binário) — não abre no navegador; use a **6333**.

### 3. API
```bash
uv run uvicorn app.main:app --reload --port 8000
curl -i http://127.0.0.1:8000/health   # Qdrant no ar -> 200 {"status":"ok",...}; fora -> 503 "degraded"
```

### Encerrar
```bash
docker compose down     # para o Qdrant (mantém o volume); Ctrl+C encerra a API
```

## Testes

Rodam **sem Docker** (dependências externas são isoladas nos testes):
```bash
uv run pytest                 # 23 testes: health, extração, chunking e embeddings
uv run pytest -m "not model"  # pula os testes que baixam/rodam o modelo de embeddings
```

## Uso dos componentes já implementados

Coloque seu PDF em `data/private/` (pasta ignorada pelo Git).

```bash
# Sessão 02 — extrair texto por página -> data/private/<id>.json
uv run python -m app.ingestion.pdf_reader data/private/processo.pdf

# Sessão 03 — gerar chunks a partir do JSON acima -> data/private/<id>.chunks.json
uv run python -m app.ingestion.chunker data/private/processo.json --chunk-size 500 --overlap 50

# Sessão 04 — explorar similaridade: pergunta vs. trechos (texto → vetor, local)
uv run python -m app.embeddings.embedder "qual o valor da causa?" \
  "atribui-se à causa o valor de R$ ..." "audiência remarcada para ..."
```

A extração classifica cada página em `text` / `needs_ocr` / `mixed` / `empty`; o
chunking preserva a origem (`document_id`, `page_number`) e gera `chunk_id`
determinístico; os embeddings (384 dims, normalizados) rodam localmente via
FastEmbed. Detalhes e experimentos em cada SPEC e no `LEARNING.md`.

> A 1ª execução do embedder baixa os pesos do modelo (público, ~centenas de MB) e
> depois roda offline — nenhum conteúdo dos autos sai da máquina.

## O que estou aprendendo

O `LEARNING.md` registra, por sessão, o conceito, os experimentos e as dúvidas em
aberto. Alguns destaques:

- **`/health` verifica a dependência, não só a API:** Qdrant fora → `503 degraded`
  controlado, sem stacktrace (Sessão 01).
- **Extração ≠ OCR:** página escaneada é imagem, não texto; por isso cada página
  recebe um status objetivo em vez de um limiar arbitrário (Sessão 02).
- **Chunk nunca cruza página:** é o que mantém a citação "está na página X"
  verificável; o `overlap` costura frases cortadas na fronteira (Sessão 03).

## Documentação

- [`docs/prd.md`](docs/prd.md) — visão de produto do laboratório.
- [`docs/adr/`](docs/adr/) — decisões arquiteturais com alternativas e trade-offs
  (ex.: Qdrant local via Docker).
- [`docs/specs/`](docs/specs/) — uma SPEC por sessão (objetivo, requisitos,
  critérios de aceite) e, quando necessário, um `plan.md` com o design e as tarefas.
- [`LEARNING.md`](LEARNING.md) — registro de aprendizado por sessão.

## Metodologia (SDD)

O projeto segue **Spec-Driven Development**: cada sessão entrega **um conceito**,
com SPEC e critérios de aceite aprovados **antes** do código, implementação com
testes automatizados e um registro no `LEARNING.md`. A regra é não avançar de
sessão sem demonstrar o critério de conclusão. A primeira versão evita
deliberadamente LangChain, agentes e interface web — o objetivo é entender os
componentes diretamente.

## Privacidade e limites

- Nunca commitar PDFs reais, textos extraídos, embeddings persistidos ou dados
  pessoais. O `.gitignore` já cobre `data/private/`, `data/qdrant_storage/` e `.env`.
- Qdrant fica acessível apenas em `127.0.0.1`; não expor a porta sem proteção.
- Testes usam apenas dados fictícios.
- Identificar movimentações presentes nos autos **não** equivale a consultar o
  andamento oficial atualizado do processo.

## Escopo do MVP

**Incluído:** um PDF por vez, com texto digital; perguntas em português; busca
vetorial; respostas com páginas verificáveis.

**Fora do escopo inicial:** OCR automático, consulta a sistemas do tribunal,
cálculo de prazos, múltiplos processos, interface web, autenticação multiusuário,
busca híbrida, agentes e MCP.
