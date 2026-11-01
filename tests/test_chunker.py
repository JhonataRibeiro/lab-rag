"""Testes do chunker (Sessão 03). Usam texto FICTÍCIO em memória."""

import json

import pytest

from app.ingestion.chunker import (
    chunk_document,
    chunk_text,
    make_chunk_id,
    save_chunks,
)


def _doc(pages):
    """Monta um resultado no formato da Sessão 02."""
    return {
        "document_id": "proc-teste",
        "source": "proc-teste.pdf",
        "page_count": len(pages),
        "pages": [
            {"page_number": i, "text": t, "char_count": len(t), "status": "text"}
            for i, t in enumerate(pages, start=1)
        ],
    }


def reconstruct(chunks, overlap):
    """Reconstrói o texto de uma página removendo a sobreposição."""
    out = ""
    for i, c in enumerate(chunks):
        out += c["text"] if i == 0 else c["text"][overlap:]
    return out


def test_deterministic_ids():  # CA4
    assert make_chunk_id("doc", 1, 0) == "doc-p0001-c0000"
    doc = _doc(["x" * 1200])
    a = chunk_document(doc, 500, 50)
    b = chunk_document(doc, 500, 50)
    assert [c["chunk_id"] for c in a["chunks"]] == [c["chunk_id"] for c in b["chunks"]]


def test_size_and_overlap():  # CA2
    text = "".join(str(i % 10) for i in range(1050))  # 1050 chars
    pieces = chunk_text(text, 500, 50)
    # nenhum chunk excede chunk_size
    assert all(end - start <= 500 for start, end, _ in pieces)
    # sobreposição entre vizinhos == overlap
    for (s1, e1, _), (s2, e2, _) in zip(pieces, pieces[1:]):
        assert e1 - s2 == 50


def test_metadata():  # CA1
    result = chunk_document(_doc(["a" * 700]), 300, 50)
    for c in result["chunks"]:
        for key in ("chunk_id", "document_id", "page_number", "text"):
            assert key in c


def test_traceability():  # CA3
    p1 = "AAAA" * 200  # 800 chars, página 1
    p2 = "BBBB" * 200  # 800 chars, página 2
    result = chunk_document(_doc([p1, p2]), 300, 50)
    pages = {1: p1, 2: p2}
    for c in result["chunks"]:
        page_text = pages[c["page_number"]]
        # o texto do chunk é exatamente a fatia [start:end] da sua página
        assert c["text"] == page_text[c["start"] : c["end"]]
        # e é substring da sua página (sem mistura entre páginas)
        assert c["text"] in page_text


def test_integrity():  # CA5
    text = "Peticao ficticia. " * 100
    result = chunk_document(_doc([text]), 250, 40)
    assert reconstruct(result["chunks"], 40) == text


def test_validation_overlap():  # CA6
    with pytest.raises(ValueError):
        chunk_text("abc", chunk_size=100, overlap=100)
    with pytest.raises(ValueError):
        chunk_text("abc", chunk_size=100, overlap=150)


def test_short_text_single_chunk():  # CA6
    pieces = chunk_text("curto", chunk_size=500, overlap=50)
    assert len(pieces) == 1
    assert pieces[0][2] == "curto"


def test_empty_page_no_chunks():  # CA6
    doc = {
        "document_id": "d",
        "source": "d.pdf",
        "pages": [
            {"page_number": 1, "text": "", "status": "needs_ocr"},
            {"page_number": 2, "text": "", "status": "empty"},
        ],
    }
    assert chunk_document(doc, 500, 50)["chunk_count"] == 0


def test_save_chunks(tmp_path):  # CA8 / R6
    result = chunk_document(_doc(["z" * 900]), 400, 40)
    out = save_chunks(result, out_dir=tmp_path)
    assert out.name == "proc-teste.chunks.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["chunk_size"] == 400
    assert data["chunk_count"] == len(data["chunks"])
