"""Testes da extração de PDF (Sessão 02).

Geram um PDF FICTÍCIO em tempo de teste cobrindo os 4 status. Nunca usam
conteúdo real de autos.
"""

import json

import pymupdf
import pytest

from app.ingestion.pdf_reader import classify, extract_pdf, save_json


def _make_sample_pdf(path):
    """Cria um PDF com 4 páginas: text, needs_ocr, mixed e empty."""
    doc = pymupdf.open()

    # imagem fictícia reutilizável (quadrado cinza)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 20, 20))
    pix.clear_with(200)

    # p1: só texto -> text
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Peticao inicial ficticia. Conteudo de teste.", fontsize=12)

    # p2: só imagem -> needs_ocr
    p2 = doc.new_page()
    p2.insert_image(pymupdf.Rect(72, 72, 172, 172), pixmap=pix)

    # p3: texto + imagem -> mixed
    p3 = doc.new_page()
    p3.insert_text((72, 72), "Anexo com imagem", fontsize=12)
    p3.insert_image(pymupdf.Rect(72, 120, 172, 220), pixmap=pix)

    # p4: em branco -> empty
    doc.new_page()

    doc.save(str(path))
    doc.close()


@pytest.fixture
def sample_pdf(tmp_path):
    pdf = tmp_path / "ficticio.pdf"
    _make_sample_pdf(pdf)
    return pdf


def test_classify_pure_function():
    assert classify(10, 0) == "text"
    assert classify(0, 1) == "needs_ocr"
    assert classify(10, 1) == "mixed"
    assert classify(0, 0) == "empty"


def test_page_count_and_order(sample_pdf):
    result = extract_pdf(sample_pdf)
    assert result["page_count"] == 4
    assert [p["page_number"] for p in result["pages"]] == [1, 2, 3, 4]


def test_statuses_and_signals(sample_pdf):
    by_num = {p["page_number"]: p for p in extract_pdf(sample_pdf)["pages"]}

    # text
    assert by_num[1]["status"] == "text"
    assert by_num[1]["char_count"] > 0
    assert by_num[1]["image_count"] == 0

    # needs_ocr
    assert by_num[2]["status"] == "needs_ocr"
    assert by_num[2]["char_count"] == 0
    assert by_num[2]["image_count"] > 0

    # mixed
    assert by_num[3]["status"] == "mixed"
    assert by_num[3]["char_count"] > 0
    assert by_num[3]["image_count"] > 0

    # empty
    assert by_num[4]["status"] == "empty"
    assert by_num[4]["char_count"] == 0
    assert by_num[4]["image_count"] == 0


def test_summary(sample_pdf):
    assert extract_pdf(sample_pdf)["summary"] == {
        "text": 1,
        "needs_ocr": 1,
        "mixed": 1,
        "empty": 1,
    }


def test_save_json(sample_pdf, tmp_path):
    result = extract_pdf(sample_pdf, document_id="processo-teste")
    out = save_json(result, out_dir=tmp_path / "private")

    assert out.exists()
    assert out.name == "processo-teste.json"

    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["document_id"] == "processo-teste"
    assert data["page_count"] == 4
    assert data["summary"]["mixed"] == 1
