# SPEC 03 — Chunking

> Status: **PROPOSTA — aguardando aprovação**
> Sessão: 03 — Chunking · Conceito: segmentação com overlap, preservando página

## Objetivo

Transformar o texto extraído por página (saída da Sessão 02) em **chunks**:
pedaços menores, com tamanho e sobreposição configuráveis, cada um rastreável até
`document_id` e `page_number`, com `chunk_id` estável. Sem embeddings nem busca.

## Requisitos

### R1 — Entrada
- Lê o JSON produzido na Sessão 02 (`data/private/<document_id>.json`), com as
  páginas e seus textos.
- Módulo `app/ingestion/chunker.py` com função pública que recebe esse resultado
  (ou o caminho do JSON) e devolve a lista de chunks.

### R2 — Chunker configurável
- Parâmetros `chunk_size` (nº de caracteres) e `overlap` (nº de caracteres).
- `overlap` deve ser **menor** que `chunk_size`; caso contrário, erro explícito
  (evita janela que não avança).
- Janela deslizante: passo = `chunk_size - overlap`. O último chunk de uma página
  pode ser menor que `chunk_size`.

### R3 — Chunk não cruza página (rastreabilidade)
- O chunking é feito **por página**: cada chunk pertence a exatamente **uma** página.
- `page_number` do chunk = página de origem; o `text` do chunk é substring do
  texto daquela página.
- Páginas sem texto (`needs_ocr`, `empty`) não geram chunks.

### R4 — IDs estáveis
- `chunk_id` é **determinístico**: mesma entrada → mesmos IDs (reexecução idempotente).
- Formato derivado de `document_id` + `page_number` + índice do chunk na página.

### R5 — Metadados do chunk
- Cada chunk expõe, no mínimo: `chunk_id`, `document_id`, `page_number`, `text`.
- Também: `chunk_index` (ordinal do chunk na página), `char_count`, e offsets
  `start`/`end` dentro do texto da página (úteis para auditoria/depuração).

### R6 — Saída JSON intermediária
- Grava em `data/private/<document_id>.chunks.json` (pasta **ignorada** pelo Git).
- Estrutura:
  ```json
  {
    "document_id": "processo-123",
    "source": "processo-123.pdf",
    "chunk_size": 500,
    "overlap": 50,
    "chunk_count": 3,
    "chunks": [
      {"chunk_id": "processo-123-p0001-c0000", "document_id": "processo-123",
       "page_number": 1, "chunk_index": 0, "text": "...", "char_count": 500,
       "start": 0, "end": 500}
    ]
  }
  ```

### R7 — Execução por linha de comando
- Ex.: `uv run python -m app.ingestion.chunker data/private/processo-123.json --chunk-size 500 --overlap 50`
- Imprime resumo (nº de chunks, nº de páginas que geraram chunks) e grava o JSON.

### R8 — Privacidade
- Entrada e saída em `data/private/` (ignorada pelo Git).
- Testes usam **apenas texto fictício** gerado em tempo de teste.

## Critérios de aceite

- [ ] **CA1** — Cada chunk contém os metadados mínimos: `chunk_id`, `document_id`,
      `page_number`, `text`.
- [ ] **CA2** — `chunk_size` e `overlap` são respeitados: nenhum chunk excede
      `chunk_size`; chunks consecutivos da mesma página se sobrepõem em `overlap` caracteres.
- [ ] **CA3** — Rastreabilidade: o `text` de cada chunk é substring do texto da sua
      página; nenhum chunk mistura texto de páginas diferentes.
- [ ] **CA4** — `chunk_id` determinístico: reexecutar sobre a mesma entrada produz
      exatamente os mesmos IDs.
- [ ] **CA5** — Integridade: reconstruindo o texto da página a partir dos seus
      chunks (removendo o overlap) obtém-se o texto original, sem perda nem alteração.
- [ ] **CA6** — Validação: `overlap >= chunk_size` gera erro; texto menor que
      `chunk_size` vira 1 chunk; página sem texto gera 0 chunks.
- [ ] **CA7** — `pytest` passa, cobrindo CA1–CA6 com texto fictício.
- [ ] **CA8** — A CLI roda sobre um JSON da Sessão 02 e grava o `.chunks.json` com resumo.

## Fora do escopo

- Embeddings, indexação, busca, geração.
- Chunking por tokens do modelo (aqui é por caractere).
- Segmentação semântica / por parágrafo / por sentença (fica como experimento).
- Normalização/limpeza do texto (quebras de linha, hifenização) além do necessário.

## Decisões

- **Chunk por página** (não global): garante que toda citação do RAG aponte para
  uma página verificável. Trade-off: um parágrafo que atravessa a quebra de página
  não é costurado — aceitável no MVP.
- **Corte por caractere, "duro"** (sem snap para espaço/sentença): simples, exato e
  testável; casa com o experimento 300/500/800. Snap em fronteira de palavra fica
  como experimento (melhora leitura, torna o tamanho aproximado).
- **ID posicional determinístico** (`<doc>-p<página>-c<índice>`): legível e estável,
  base para a reindexação idempotente da Sessão 05.

## Experimentos propostos (após implementação aprovada)

1. **Tamanho do chunk:** gerar chunks com `chunk_size` = 300, 500 e 800 (overlap fixo)
   e comparar nº de chunks e como as frases ficam cortadas.
2. **Efeito do overlap:** fixar `chunk_size` e variar `overlap` (0, 50, 100);
   observar a redundância entre chunks vizinhos e o custo (mais chunks).
