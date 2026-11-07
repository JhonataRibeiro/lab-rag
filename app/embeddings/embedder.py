"""Gerador local de embeddings (Sessão 04).

Dado um texto em português, produz um vetor de dimensão conhecida e consistente
usando **FastEmbed** (ONNX, roda em CPU, sem PyTorch). O modelo é o do ADR 0002
— MiniLM multilíngue, 384 dimensões, vetores normalizados, sem prefixos de
query/passagem — e é configurável em `app.config.settings.embedding_model`.

Privacidade: o download **único** dos pesos é de um modelo público (HuggingFace);
nenhum conteúdo dos autos sai da máquina. A inferência é local/offline após o cache.

Esta sessão **não** indexa no Qdrant (isso é a Sessão 05).
"""

from __future__ import annotations

import argparse
import math
from functools import lru_cache

from app.config import settings


@lru_cache(maxsize=1)
def _model():
    """Carrega o modelo FastEmbed **uma vez por processo** (cacheado).

    Import tardio: adiar o custo (e a dependência) para quando o modelo for de
    fato necessário — o helper puro `cosine_similarity` roda sem tocar nisso.
    """
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=settings.embedding_model)


def _l2_normalize(vector: list[float]) -> list[float]:
    """Divide pelo módulo L2 -> vetor unitário (‖v‖ = 1). Vetor nulo volta igual."""
    norm = math.sqrt(sum(x * x for x in vector))
    if norm == 0.0:
        return vector
    return [x / norm for x in vector]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Recebe N textos e devolve N vetores, **um por texto, na mesma ordem**.

    Normaliza (L2) os vetores explicitamente: ao contrário do que o ADR 0002
    assumiu, este modelo no FastEmbed **não** entrega vetores normalizados
    (mean-pooling sem normalização; ‖v‖ ~ 3–5). Normalizar aqui garante ‖v‖ = 1
    para a similaridade de cosseno e para a coleção Cosine do Qdrant (Sessão 05).
    """
    return [_l2_normalize(vector.tolist()) for vector in _model().embed(texts)]


def dimension() -> int:
    """Dimensão do modelo, medida em runtime (ex.: 384 para o MiniLM do ADR 0002)."""
    return len(embed_texts(["probe"])[0])


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Similaridade de cosseno **pura** — não depende do modelo.

    Normaliza internamente, então é robusta a vetores não normalizados.
    Vetores iguais -> 1.0; ortogonais -> 0.0; vetor nulo -> 0.0 (sem divisão por zero).
    """
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def rank_by_similarity(question: str, texts: list[str]) -> list[tuple[str, float]]:
    """Embeda `question` + `texts` e ordena os textos do mais ao menos similar."""
    vectors = embed_texts([question, *texts])
    query, docs = vectors[0], vectors[1:]
    scored = [(text, cosine_similarity(query, doc)) for text, doc in zip(texts, docs)]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Imprime a similaridade de cosseno de cada texto com a pergunta."
    )
    parser.add_argument("question", help="a pergunta")
    parser.add_argument("texts", nargs="+", help="um ou mais textos para comparar")
    args = parser.parse_args(argv)

    print(f"Modelo: {settings.embedding_model} (dim={dimension()})")
    print(f"Pergunta: {args.question}\n")
    for text, score in rank_by_similarity(args.question, args.texts):
        print(f"  {score:.4f}  {text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
