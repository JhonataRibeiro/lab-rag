"""Testes dos embeddings (Sessão 04). Usam apenas texto FICTÍCIO.

Dois grupos:
- **Sempre rodam (offline, rápidos):** o helper puro `cosine_similarity` e o
  nome do modelo em config.
- **Marcados `@pytest.mark.model`:** exercitam o modelo real (a 1ª execução
  baixa o cache). Rode só os rápidos com: `uv run pytest -m "not model"`.
"""

import math

import pytest

from app.config import settings
from app.embeddings import embedder

# dimensão esperada do modelo do ADR 0002 (MiniLM multilíngue)
EXPECTED_DIM = 384


# ---- Sempre rodam (offline) -------------------------------------------------


def test_cosine_pure():  # CA5
    assert math.isclose(embedder.cosine_similarity([1, 2, 3], [1, 2, 3]), 1.0, abs_tol=1e-9)
    assert math.isclose(embedder.cosine_similarity([1, 0], [0, 1]), 0.0, abs_tol=1e-9)
    # robusto a escala (normaliza internamente) e a vetor nulo (sem divisão por zero)
    assert math.isclose(embedder.cosine_similarity([1, 0], [5, 0]), 1.0, abs_tol=1e-9)
    assert embedder.cosine_similarity([0, 0], [1, 2]) == 0.0


def test_model_name():  # CA6
    assert settings.embedding_model == (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )


# ---- Dependem do modelo (1ª vez baixa o cache) ------------------------------


@pytest.mark.model
def test_dimension_count():  # CA1
    textos = ["autos do processo", "valor da causa", "audiência remarcada"]
    vetores = embedder.embed_texts(textos)
    assert len(vetores) == len(textos)
    assert all(len(v) == EXPECTED_DIM for v in vetores)


@pytest.mark.model
def test_dimension_known():  # CA6
    assert embedder.dimension() == EXPECTED_DIM


@pytest.mark.model
def test_determinism():  # CA2
    a = embedder.embed_texts(["mesmo texto ficticio"])[0]
    b = embedder.embed_texts(["mesmo texto ficticio"])[0]
    assert all(math.isclose(x, y, abs_tol=1e-6) for x, y in zip(a, b))


@pytest.mark.model
def test_normalized():  # CA3
    v = embedder.embed_texts(["texto qualquer para medir a norma"])[0]
    norma = math.sqrt(sum(x * x for x in v))
    assert 0.99 <= norma <= 1.01


@pytest.mark.model
def test_semantic_order():  # CA4
    pergunta = "qual o valor da causa?"
    relacionado = "atribui-se à causa o valor de R$ 10.000,00"
    nao_relacionado = "a audiência foi remarcada para a próxima semana"
    ranking = dict(embedder.rank_by_similarity(pergunta, [relacionado, nao_relacionado]))
    assert ranking[relacionado] > ranking[nao_relacionado]
