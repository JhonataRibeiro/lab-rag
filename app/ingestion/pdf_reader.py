"""Extração de PDF por página (Sessão 02).

Lê um PDF local com PyMuPDF e devolve, por página, o texto extraído e sinais
objetivos (nº de caracteres e nº de imagens), classificando cada página quanto
à necessidade de OCR. Tudo local — nenhum conteúdo sai da máquina.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf  # PyMuPDF (antigo `fitz`)

# Saída intermediária fica na pasta privada (ignorada pelo Git).
PRIVATE_DIR = Path("data/private")


def classify(char_count: int, image_count: int) -> str:
    """Deriva o status da página a partir de sinais objetivos (sem threshold).

    - text       : tem texto, sem imagem (página digital pura)
    - needs_ocr  : sem texto, com imagem (escaneada)
    - mixed      : tem texto e imagem (candidata a OCR)
    - empty      : sem texto e sem imagem (página em branco)
    """
    has_text = char_count > 0
    has_image = image_count > 0
    if has_text and not has_image:
        return "text"
    if not has_text and has_image:
        return "needs_ocr"
    if has_text and has_image:
        return "mixed"
    return "empty"


def extract_pdf(pdf_path: str | Path, document_id: str | None = None) -> dict:
    """Extrai o conteúdo de um PDF, uma entrada por página.

    Retorna um dict com document_id, source, page_count, summary (contagem por
    status) e pages (page_number 1-based, text, char_count, image_count, status).
    """
    pdf_path = Path(pdf_path)
    document_id = document_id or pdf_path.stem

    pages: list[dict] = []
    summary = {"text": 0, "needs_ocr": 0, "mixed": 0, "empty": 0}

    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            text = page.get_text().strip()
            char_count = len(text)
            image_count = len(page.get_images())
            status = classify(char_count, image_count)
            summary[status] += 1
            pages.append(
                {
                    "page_number": page_number,
                    "text": text,
                    "char_count": char_count,
                    "image_count": image_count,
                    "status": status,
                }
            )

    return {
        "document_id": document_id,
        "source": pdf_path.name,
        "page_count": len(pages),
        "summary": summary,
        "pages": pages,
    }


def save_json(result: dict, out_dir: Path = PRIVATE_DIR) -> Path:
    """Grava o resultado em <out_dir>/<document_id>.json e devolve o caminho."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{result['document_id']}.json"
    out_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out_path


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("uso: python -m app.ingestion.pdf_reader <caminho.pdf> [document_id]")
        return 2

    result = extract_pdf(argv[0], argv[1] if len(argv) > 1 else None)
    out_path = save_json(result)

    s = result["summary"]
    print(f"Documento: {result['document_id']}  ({result['page_count']} páginas)")
    print(
        f"  text={s['text']}  needs_ocr={s['needs_ocr']}  "
        f"mixed={s['mixed']}  empty={s['empty']}"
    )
    print(f"JSON salvo em: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
