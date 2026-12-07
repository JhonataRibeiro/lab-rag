# PLANO 05 — Indexação no Qdrant (design + tarefas)

> Status: **PROPOSTA — aguardando aprovação**
> Traduz a SPEC 05 em design + passos verificáveis. Ver `spec.md`.

## Design técnico

### Arquivos
- `app/vectorstore/qdrant_store.py` — **estender** (já tem `ping`): fábrica de
  cliente + operações de coleção.
- `app/vectorstore/indexer.py` — novo: orquestra embeddings + upsert + CLI.
- `app/config.py` — adicionar `qdrant_collection` (default `rag_chunks`).
- `tests/test_indexer.py` — novo (Qdrant em memória + embedder stub).
- `README.md` — seção "Como executar — Sessão 05".
- Sem novas dependências (`qdrant-client` já está no projeto).

### API

`qdrant_store.py` (acréscimos):
```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

def get_client(location: str | None = None) -> QdrantClient:
    # default: settings.qdrant_url; ":memory:" nos testes

def ensure_collection(client, name: str, dim: int, distance=Distance.COSINE) -> None:
    # cria se não existir (idempotente)

def delete_by_document(client, name: str, document_id: str) -> None:
    # remove pontos cujo payload.document_id == document_id

def upsert_points(client, name: str, points: list[PointStruct]) -> None

def count_points(client, name: str) -> int
```

`indexer.py`:
```python
import uuid
NAMESPACE = uuid.UUID("...")   # fixo, para uuid5 determinístico

def point_id(chunk_id: str) -> str:
    return str(uuid.uuid5(NAMESPACE, chunk_id))

def index_chunks(source, *, client=None, embed=embed_texts, collection=None) -> dict:
    # 1. carrega chunks (dict ou caminho)
    # 2. dim = len(embed(["probe"])[0]); ensure_collection
    # 3. delete_by_document(document_id)
    # 4. vetores = embed([c["text"] ...]); monta PointStruct(id, vector, payload)
    # 5. upsert; retorna {collection, dim, indexed, total_points}

def main(argv=None) -> int   # CLI: <chunks.json>
```
- `embed` é injetável → testes passam um stub; produção usa `embed_texts` real.
- `payload` = `{document_id, page_number, chunk_id, text}` (+ `chunk_index`).

## Tarefas → critérios de aceite → testes

| # | Tarefa | Atende | Teste |
|---|---|---|---|
| T1 | `config.qdrant_collection` | — | — |
| T2 | `get_client` / `ensure_collection` | CA1 | `test_ensure_collection` |
| T3 | `point_id` (uuid5 determinístico) | CA5 | `test_point_id_deterministic` |
| T4 | `index_chunks` (embed+payload+upsert) | CA2, CA3 | `test_index_counts_and_payload` |
| T5 | `delete_by_document` + ordem no index | CA4 | `test_idempotent_reingest` |
| T6 | recuperar ponto por filtro | CA6 | `test_query_by_filter` |
| T7 | CLI | CA8 | validação manual |
| T8 | README: comandos da Sessão 05 | — | — |

### Matriz de testes (Qdrant em memória + embedder stub)
- `embed_stub(texts)` → vetor determinístico de dim fixa (ex.: 8) por texto
  (hash simples), para não depender do modelo real.
- **CA1** `test_ensure_collection`: cria; segunda chamada é no-op; dim/distância corretas.
- **CA3/CA2** `test_index_counts_and_payload`: indexa N chunks → N pontos; payload tem as 4 chaves.
- **CA4** `test_idempotent_reingest`: indexar 2x → total de pontos igual.
- **CA5** `test_point_id_deterministic`: `point_id("x")` estável entre chamadas.
- **CA6** `test_query_by_filter`: `scroll`/`retrieve` por `document_id` devolve o payload.

## Privacidade
- Testes 100% em memória e offline (sem Docker, sem baixar modelo).
- CLI lê de `data/private/` e grava só no Qdrant local (`127.0.0.1`).

## Ordem de execução
T1 → T2 → T3 → T4 → T5 → T6 (testes acompanham) → T7 → T8 → `uv run pytest`.

## Riscos / notas
- **Ponto de atenção didático:** `chunk_id` legível ≠ id de ponto do Qdrant (int/UUID).
- A CLI (CA8) exige o Qdrant no ar (`docker compose up -d`); os testes não.
- Se a dimensão do payload/coleção divergir do modelo, o Qdrant rejeita o upsert —
  bom momento para observar o erro (experimento implícito).
