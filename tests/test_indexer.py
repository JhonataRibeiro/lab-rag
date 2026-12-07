"""Testes da indexação (Sessão 05).

Usam Qdrant **em memória** (sem Docker) e um embedder **stub** determinístico
(sem baixar o modelo). Nenhum dado real.
"""

import pytest
from qdrant_client import models

from app.vectorstore import qdrant_store
from app.vectorstore.indexer import index_chunks, point_id

DIM = 8


def embed_stub(texts):
    """Vetor determinístico de dim 8 por texto (sem modelo). Sempre > 0."""
    vecs = []
    for t in texts:
        base = sum(ord(ch) for ch in t) or 1
        vecs.append([((base * (i + 1)) % 97 + 1) / 98.0 for i in range(DIM)])
    return vecs


def _chunks(doc_id="doc", n=3):
    return {
        "document_id": doc_id,
        "source": f"{doc_id}.pdf",
        "chunks": [
            {
                "chunk_id": f"{doc_id}-p0001-c{i:04d}",
                "document_id": doc_id,
                "page_number": 1,
                "chunk_index": i,
                "text": f"trecho fictício numero {i}",
            }
            for i in range(n)
        ],
    }


@pytest.fixture
def client():
    return qdrant_store.get_client(location=":memory:")


def test_point_id_deterministic():  # CA5
    assert point_id("doc-p0001-c0000") == point_id("doc-p0001-c0000")
    assert point_id("a") != point_id("b")


def test_ensure_collection(client):  # CA1
    qdrant_store.ensure_collection(client, "c", DIM)
    assert client.collection_exists("c")
    qdrant_store.ensure_collection(client, "c", DIM)  # no-op
    assert client.collection_exists("c")


def test_index_counts_and_payload(client):  # CA2, CA3
    r = index_chunks(_chunks(n=3), client=client, embed=embed_stub, collection="c")
    assert r["dimension"] == DIM
    assert r["indexed"] == 3
    assert r["total_points"] == 3

    points, _ = client.scroll("c", with_payload=True, limit=10)
    payload = points[0].payload
    for key in ("document_id", "page_number", "chunk_id", "text"):
        assert key in payload


def test_idempotent_reingest(client):  # CA4
    index_chunks(_chunks(n=3), client=client, embed=embed_stub, collection="c")
    r2 = index_chunks(_chunks(n=3), client=client, embed=embed_stub, collection="c")
    assert r2["total_points"] == 3  # sem duplicar


def test_reingest_fewer_chunks_no_orphans(client):  # CA4 (robustez)
    index_chunks(_chunks(n=5), client=client, embed=embed_stub, collection="c")
    r = index_chunks(_chunks(n=2), client=client, embed=embed_stub, collection="c")
    assert r["total_points"] == 2  # apaga-por-documento removeu os órfãos


def test_query_by_filter(client):  # CA6
    index_chunks(_chunks(doc_id="proc", n=2), client=client, embed=embed_stub, collection="c")
    points, _ = client.scroll(
        "c",
        scroll_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id", match=models.MatchValue(value="proc")
                )
            ]
        ),
        with_payload=True,
        limit=10,
    )
    assert len(points) == 2
    assert points[0].payload["document_id"] == "proc"
