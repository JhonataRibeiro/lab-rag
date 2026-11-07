# PLANO 04 — Embeddings (design + tarefas)

> Status: **IMPLEMENTADO** (Sessão 04)
> Traduz a SPEC 04 em design + passos verificáveis. Ver `spec.md` e ADR 0002.
>
> **Ajuste na execução:** `embed_texts` normaliza L2 explicitamente — o modelo,
> no FastEmbed, não entrega vetores normalizados (achado da Sessão 04; ver ADR 0002).
> A API inclui também `rank_by_similarity(question, texts)`, usada pela CLI e pelo
> teste de ordenação semântica.

## Design técnico

### Arquivos
- `app/embeddings/__init__.py` (vazio) e `app/embeddings/embedder.py` (novo).
- `app/config.py` — adicionar `embedding_model` (default do ADR 0002).
- `tests/test_embedder.py` — novos testes (helper puro + modelo).
- `pyproject.toml` — dependência `fastembed`.
- `README.md` — seção "Como executar — Sessão 04".

### API pública (`embedder.py`)
```python
import math
from functools import lru_cache
from fastembed import TextEmbedding
from app.config import settings

@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    return TextEmbedding(model_name=settings.embedding_model)   # cache por processo

def embed_texts(texts: list[str]) -> list[list[float]]:
    return [v.tolist() for v in _model().embed(texts)]          # 1 vetor por texto

def dimension() -> int:
    return len(embed_texts(["probe"])[0])                      # dimensão do modelo

def cosine_similarity(a, b) -> float:
    # puro; normaliza internamente; sem dependover do modelo
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a)); nb = math.sqrt(sum(y*y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot/(na*nb)

def main(argv=None) -> int:   # CLI: <pergunta> <texto1> <texto2> ...
    ...
```

### Comportamento
- `embed_texts` preserva a ordem de entrada; `_model()` carrega o modelo uma vez.
- CLI: embeda `pergunta` + textos, calcula `cosine_similarity(pergunta, texto_i)`,
  imprime ordenado do mais para o menos similar.

## Tarefas → critérios de aceite → testes

| # | Tarefa | Atende | Teste |
|---|---|---|---|
| T1 | `cosine_similarity` (helper puro) | CA5 | `test_cosine_pure` |
| T2 | `config.embedding_model` + default | CA6 | `test_model_name` |
| T3 | `embed_texts` + `_model()` cacheado | CA1, CA2 | `test_dimension_count`, `test_determinism` |
| T4 | `dimension()` | CA6 | `test_dimension_known` |
| T5 | Validar normalização | CA3 | `test_normalized` |
| T6 | Ordenação semântica (pergunta vs trechos) | CA4 | `test_semantic_order` |
| T7 | CLI | CA8 | validação manual |
| T8 | README: comandos da Sessão 04 | — | — |

### Matriz de testes (resumo)
- **Sempre rodam (offline, rápidos):** `test_cosine_pure` (iguais→1.0, ortogonais→0.0),
  `test_model_name`.
- **Dependem do modelo (1ª vez baixa o cache):** `test_dimension_count`,
  `test_determinism`, `test_dimension_known`, `test_normalized`, `test_semantic_order`.
  - Usar textos fictícios; marcar com um marker (ex.: `@pytest.mark.model`) para
    poder rodar só os rápidos com `-m "not model"` quando offline.

## Privacidade
- Download único de pesos públicos (não é envio de autos). Inferência local.
- Testes usam texto fictício; nenhuma leitura de `data/private/` nesta sessão.

## Ordem de execução
T1 → T2 → T3 → T4 → T5 → T6 (testes acompanham) → T7 → T8 → `uv run pytest`.

## Riscos / notas
- **1ª execução baixa o modelo** (centenas de MB) — pode demorar e exige rede uma
  vez. Documentar no README. Depois roda offline.
- Tolerâncias: determinismo e norma comparados com `math.isclose(..., abs_tol=1e-6)`
  / faixa `0.99–1.01` para a norma.
