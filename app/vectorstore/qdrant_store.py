"""Operações do armazenamento vetorial (Qdrant).

Inclui a checagem de saúde (Sessão 01) e as operações de coleção/pontos usadas
na indexação (Sessão 05). O cliente é criado sob demanda; nos testes usa-se o
modo em memória (`get_client(location=":memory:")`), sem Docker.
"""

from __future__ import annotations

from qdrant_client import QdrantClient, models

from app.config import settings


def get_client(location: str | None = None) -> QdrantClient:
    """Cria um cliente Qdrant.

    `location=":memory:"` -> instância local em memória (testes, sem Docker).
    Sem `location` -> conecta no Qdrant configurado (`settings.qdrant_url`).
    """
    if location is not None:
        return QdrantClient(location=location)
    return QdrantClient(url=settings.qdrant_url, timeout=settings.qdrant_timeout)


def ping() -> bool:
    """Checa a conectividade real com o Qdrant. Nunca lança exceção."""
    client = get_client()
    try:
        client.get_collections()
        return True
    except Exception:
        return False
    finally:
        client.close()


def ensure_collection(
    client: QdrantClient,
    name: str,
    dim: int,
    distance: models.Distance = models.Distance.COSINE,
) -> None:
    """Cria a coleção se ainda não existir (idempotente)."""
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config=models.VectorParams(size=dim, distance=distance),
        )


def delete_by_document(client: QdrantClient, name: str, document_id: str) -> None:
    """Remove todos os pontos cujo payload.document_id == document_id."""
    client.delete(
        collection_name=name,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id),
                    )
                ]
            )
        ),
    )


def upsert_points(
    client: QdrantClient, name: str, points: list[models.PointStruct]
) -> None:
    """Insere/atualiza pontos (idempotente por id)."""
    client.upsert(collection_name=name, points=points)


def count_points(client: QdrantClient, name: str) -> int:
    """Total exato de pontos na coleção."""
    return client.count(collection_name=name, exact=True).count
