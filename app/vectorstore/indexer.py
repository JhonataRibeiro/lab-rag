"""Indexação de chunks no Qdrant (Sessão 05).

Lê o JSON de chunks (Sessão 03), embeda cada chunk (Sessão 04) e persiste como
pontos no Qdrant, com payload rastreável. Reingestão idempotente: remove os
pontos do documento antes de inserir os novos. Tudo local.
"""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

from qdrant_client import QdrantClient, models

from app.config import settings
from app.embeddings.embedder import embed_texts
from app.vectorstore import qdrant_store

# Namespace fixo -> uuid5 determinístico a partir do chunk_id (que já é estável).
_NAMESPACE = uuid.UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")


def point_id(chunk_id: str) -> str:
    """UUID determinístico para o ponto, derivado do chunk_id legível.

    O Qdrant exige int/UUID como id; o chunk_id legível fica no payload.
    """
    return str(uuid.uuid5(_NAMESPACE, chunk_id))


def _load(source: dict | str | Path) -> dict:
    if isinstance(source, (str, Path)):
        return json.loads(Path(source).read_text(encoding="utf-8"))
    return source


def index_chunks(
    source: dict | str | Path,
    *,
    client: QdrantClient | None = None,
    embed=embed_texts,
    collection: str | None = None,
) -> dict:
    """Indexa os chunks de um documento no Qdrant.

    `embed` é injetável (testes usam um stub determinístico; produção usa o
    embedder real). Retorna um resumo com coleção, dimensão, indexados e total.
    """
    data = _load(source)
    document_id = data["document_id"]
    chunks = data["chunks"]
    collection = collection or settings.qdrant_collection
    client = client or qdrant_store.get_client()

    # Dimensão vem do próprio embedder (robusto mesmo se não houver chunks).
    dim = len(embed(["probe"])[0])
    qdrant_store.ensure_collection(client, collection, dim)

    # Idempotência robusta: zera os pontos deste documento antes de reinserir.
    qdrant_store.delete_by_document(client, collection, document_id)

    points: list[models.PointStruct] = []
    if chunks:
        vectors = embed([c["text"] for c in chunks])
        for chunk, vector in zip(chunks, vectors):
            points.append(
                models.PointStruct(
                    id=point_id(chunk["chunk_id"]),
                    vector=vector,
                    payload={
                        "document_id": chunk["document_id"],
                        "page_number": chunk["page_number"],
                        "chunk_id": chunk["chunk_id"],
                        "chunk_index": chunk.get("chunk_index"),
                        "text": chunk["text"],
                    },
                )
            )
        qdrant_store.upsert_points(client, collection, points)

    return {
        "collection": collection,
        "dimension": dim,
        "indexed": len(points),
        "total_points": qdrant_store.count_points(client, collection),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Indexa chunks no Qdrant.")
    parser.add_argument("input", help="caminho do <document_id>.chunks.json (Sessão 03)")
    args = parser.parse_args(argv)

    result = index_chunks(args.input)
    print(f"Coleção: {result['collection']} (dim={result['dimension']})")
    print(f"  {result['indexed']} chunks indexados")
    print(f"  {result['total_points']} pontos na coleção")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
