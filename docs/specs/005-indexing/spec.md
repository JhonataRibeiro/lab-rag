# SPEC 05 — Indexação no Qdrant

> Status: **PROPOSTA — aguardando aprovação**
> Sessão: 05 — Indexação · Conceito: coleções, pontos, payloads e reingestão idempotente

## Objetivo

Persistir os chunks (saída da Sessão 03) no Qdrant como pontos vetoriais
consultáveis: embeddar cada chunk (Sessão 04), criar a coleção com dimensão e
distância compatíveis, gravar vetor + payload, e garantir que reingerir o mesmo
documento **não duplica** pontos. Sem endpoint de busca ainda (isso é a Sessão 06).

## Requisitos

### R1 — Coleção
- Coleção única e configurável (`app/config.py`: `qdrant_collection`, default `rag_chunks`).
- Criada com `size = dimensão do modelo` (384, da Sessão 04) e `distance = Cosine`
  (coerente com os vetores normalizados do embedder).
- Criar a coleção é idempotente: se já existir (com os mesmos parâmetros), não recria.

### R2 — Pontos e payload
- Um ponto por chunk, com:
  - **vetor** = embedding do `text` do chunk (dimensão 384);
  - **id** = UUID determinístico derivado do `chunk_id` (uuid5);
  - **payload** = no mínimo `document_id`, `page_number`, `chunk_id`, `text`.

### R3 — Entrada
- Lê `data/private/<document_id>.chunks.json` (saída da Sessão 03).
- Embeda os textos dos chunks localmente (reusa `app/embeddings/embedder.py`).

### R4 — Reingestão idempotente
- Antes de inserir, **remove os pontos do `document_id` atual** (filtro por payload)
  e então faz `upsert` dos novos. Assim, reingerir o mesmo documento mantém o total
  estável e não deixa pontos órfãos, mesmo que o chunking tenha mudado.
- IDs determinísticos garantem que o mesmo chunk sempre ocupe o mesmo ponto.

### R5 — Inspeção
- Expor a contagem de pontos da coleção (para verificação e para o experimento).
- Os dados devem ser visíveis no dashboard do Qdrant (`127.0.0.1:6333/dashboard`).

### R6 — Execução por linha de comando
- Ex.: `uv run python -m app.vectorstore.indexer data/private/processo.chunks.json`
- Imprime: coleção, dimensão, nº de chunks indexados e total de pontos na coleção.

### R7 — Privacidade
- Entrada em `data/private/`; o Qdrant roda local em `127.0.0.1`. Nada sai da máquina.
- Testes usam Qdrant **em memória** (`QdrantClient(":memory:")`) e um embedder
  fictício — sem Docker e sem baixar o modelo.

## Critérios de aceite

- [ ] **CA1** — A coleção é criada com dimensão 384 e distância Cosine; recriar
      quando já existe (mesmos parâmetros) é no-op.
- [ ] **CA2** — Cada chunk vira um ponto com vetor de dim 384 e payload contendo
      `document_id`, `page_number`, `chunk_id`, `text`.
- [ ] **CA3** — Após indexar, o total de pontos == número de chunks do documento.
- [ ] **CA4** — Idempotência: indexar o mesmo arquivo duas vezes mantém o total de
      pontos (sem duplicatas).
- [ ] **CA5** — O ID do ponto é um UUID determinístico do `chunk_id` (mesmo
      `chunk_id` → mesmo UUID).
- [ ] **CA6** — É possível recuperar um ponto por filtro (`chunk_id` ou
      `document_id`) e ler seu payload (`text`, `page_number`).
- [ ] **CA7** — `pytest` passa usando Qdrant em memória + embedder fictício
      (sem Docker, sem modelo): cobre CA1–CA6.
- [ ] **CA8** — A CLI indexa um `.chunks.json` real e o dashboard mostra a coleção.

## Fora do escopo

- Endpoint `POST /search` e ranqueamento de busca (Sessão 06).
- Múltiplas coleções / múltiplos processos simultâneos.
- Filtros avançados, quantização, sharding, otimização de performance.

## Decisões

- **Coleção única `rag_chunks`** (não uma por documento) — `document_id` no payload
  permite distinguir/filtrar; mais simples e preparado para vários documentos depois.
- **Distância Cosine** — casa com os embeddings normalizados (ADR 0002 / Sessão 04).
- **`chunk_id` → UUID determinístico (uuid5)** — o Qdrant exige int/UUID como id;
  o UUID estável dá idempotência e o `chunk_id` legível fica no payload.
- **Apagar-por-documento antes do upsert** — idempotência robusta a mudanças de
  chunking, não só à reingestão com os mesmos parâmetros.
- **Injeção do embedder nos testes** — a função de embedding é um parâmetro, então
  os testes usam um stub determinístico (rápido, offline); o real roda na CLI.

## Experimentos propostos (após implementação aprovada)

1. **Idempotência:** indexar o mesmo `.chunks.json` duas vezes e conferir que o
   total de pontos não muda; inspecionar no dashboard.
2. **Reprocessar com outro chunk_size:** regerar os chunks com `--chunk-size`
   diferente, reindexar e verificar que não sobram pontos órfãos da versão anterior.
