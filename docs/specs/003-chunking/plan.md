# PLANO 03 — Chunking (design + tarefas)

> Status: **PROPOSTA — aguardando aprovação**
> Camada intermediária do SDD: traduz a SPEC 03 (o *quê*) em *como* + passos
> verificáveis, antes de qualquer código. Ver `spec.md`.

## Design técnico

### Arquivos
- `app/ingestion/chunker.py` — novo módulo (lógica + CLI).
- `tests/test_chunker.py` — novos testes.
- `README.md` — seção "Como executar — Sessão 03".
- Sem novas dependências (usa só a biblioteca padrão: `json`, `argparse`, `pathlib`).

### API pública (`chunker.py`)
```python
def make_chunk_id(document_id: str, page_number: int, chunk_index: int) -> str
    # -> f"{document_id}-p{page_number:04d}-c{chunk_index:04d}"  (determinístico)

def chunk_text(text: str, chunk_size: int, overlap: int) -> list[tuple[int, int, str]]
    # fatiamento puro de UMA página -> [(start, end, trecho), ...]

def chunk_document(source, chunk_size: int, overlap: int) -> dict
    # source = dict da Sessão 02 OU caminho do JSON; itera páginas -> doc com chunks

def save_chunks(result: dict, out_dir: Path = PRIVATE_DIR) -> Path
    # grava <document_id>.chunks.json

def main(argv=None) -> int   # CLI: <input.json> --chunk-size --overlap
```

### Algoritmo (janela deslizante, por página)
```
valida: chunk_size > 0 e 0 <= overlap < chunk_size  (senão ValueError)
step = chunk_size - overlap
se texto vazio: retorna []        # páginas needs_ocr / empty
start = 0
enquanto start < len(texto):
    end = min(start + chunk_size, len(texto))
    emite (start, end, texto[start:end])
    se end == len(texto): para       # último chunk (pode ser menor)
    start += step
```
- `chunk_document` itera as `pages` da Sessão 02; só páginas com `text` não vazio
  geram chunks; `chunk_index` reinicia por página; `page_number` vem da página.

### Formato de saída
Conforme R6 da SPEC: `document_id`, `source`, `chunk_size`, `overlap`,
`chunk_count`, `chunks[]` com `chunk_id, document_id, page_number, chunk_index,
text, char_count, start, end`.

## Tarefas → critérios de aceite → testes

| # | Tarefa | Atende | Teste |
|---|---|---|---|
| T1 | `make_chunk_id` determinístico | CA4 | `test_deterministic_ids` |
| T2 | `chunk_text` (fatiamento + validação) | CA2, CA5, CA6 | `test_size_and_overlap`, `test_integrity`, `test_validation` |
| T3 | `chunk_document` (itera páginas, pula vazias) | CA1, CA3 | `test_metadata`, `test_traceability` |
| T4 | `save_chunks` (JSON em data/private) | CA8 (R6) | `test_save_chunks` |
| T5 | CLI com `argparse` (--chunk-size/--overlap) | CA8 | validação manual + `test_cli_smoke` |
| T6 | Suíte de testes com texto fictício | CA7 | (todos acima) |
| T7 | README: comandos da Sessão 03 | — | — |

### Matriz de testes (resumo)
- **CA1** `test_metadata`: todo chunk tem `chunk_id/document_id/page_number/text`.
- **CA2** `test_size_and_overlap`: nenhum chunk > `chunk_size`; overlap entre vizinhos == `overlap`.
- **CA3** `test_traceability`: 2 páginas; cada chunk.text == page_text[start:end]; sem mistura de páginas.
- **CA4** `test_deterministic_ids`: duas execuções → IDs idênticos.
- **CA5** `test_integrity`: reconstruir a página a partir dos chunks (remover overlap) == texto original.
- **CA6** `test_validation`: `overlap>=chunk_size` → `ValueError`; texto curto → 1 chunk; página sem texto → 0 chunks.

## Privacidade
- Entrada/saída em `data/private/` (ignorada). Testes usam texto fictício em memória.

## Ordem de execução
T1 → T2 → T3 → T4 → T5 → T6 (testes acompanham cada tarefa) → T7 → rodar `uv run pytest`.
