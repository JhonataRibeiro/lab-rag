"""Chunking do texto extraído (Sessão 03).

Transforma a saída da Sessão 02 (texto por página) em chunks menores, com
tamanho e sobreposição configuráveis. Cada chunk é feito **dentro de uma única
página**, preservando `document_id` e `page_number`, com `chunk_id` determinístico.
Tudo local.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

PRIVATE_DIR = Path("data/private")


def make_chunk_id(document_id: str, page_number: int, chunk_index: int) -> str:
    """ID determinístico e legível: mesma entrada -> mesmo ID (idempotente)."""
    return f"{document_id}-p{page_number:04d}-c{chunk_index:04d}"


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[tuple[int, int, str]]:
    """Fatia o texto de UMA página em janelas deslizantes.

    Retorna [(start, end, trecho), ...]. O último trecho pode ser menor que
    `chunk_size`. Texto vazio -> lista vazia.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size deve ser > 0")
    if not (0 <= overlap < chunk_size):
        raise ValueError("overlap deve satisfazer 0 <= overlap < chunk_size")

    n = len(text)
    if n == 0:
        return []

    step = chunk_size - overlap
    chunks: list[tuple[int, int, str]] = []
    start = 0
    while start < n:
        end = min(start + chunk_size, n)
        chunks.append((start, end, text[start:end]))
        if end == n:
            break
        start += step
    return chunks


def chunk_document(
    source: dict | str | Path, chunk_size: int, overlap: int
) -> dict:
    """Gera chunks para um documento inteiro (dict da Sessão 02 ou caminho JSON).

    Itera as páginas; apenas páginas com texto não vazio geram chunks.
    `chunk_index` reinicia a cada página.
    """
    if isinstance(source, (str, Path)):
        data = json.loads(Path(source).read_text(encoding="utf-8"))
    else:
        data = source

    document_id = data["document_id"]
    chunks: list[dict] = []

    for page in data["pages"]:
        page_number = page["page_number"]
        text = page.get("text", "")
        for chunk_index, (start, end, piece) in enumerate(
            chunk_text(text, chunk_size, overlap)
        ):
            chunks.append(
                {
                    "chunk_id": make_chunk_id(document_id, page_number, chunk_index),
                    "document_id": document_id,
                    "page_number": page_number,
                    "chunk_index": chunk_index,
                    "text": piece,
                    "char_count": len(piece),
                    "start": start,
                    "end": end,
                }
            )

    return {
        "document_id": document_id,
        "source": data.get("source"),
        "chunk_size": chunk_size,
        "overlap": overlap,
        "chunk_count": len(chunks),
        "chunks": chunks,
    }


def save_chunks(result: dict, out_dir: Path = PRIVATE_DIR) -> Path:
    """Grava em <out_dir>/<document_id>.chunks.json e devolve o caminho."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{result['document_id']}.chunks.json"
    out_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera chunks a partir do JSON de extração da Sessão 02."
    )
    parser.add_argument("input", help="caminho do <document_id>.json (Sessão 02)")
    parser.add_argument("--chunk-size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=50)
    args = parser.parse_args(argv)

    result = chunk_document(args.input, args.chunk_size, args.overlap)
    out_path = save_chunks(result)

    pages_with_chunks = len({c["page_number"] for c in result["chunks"]})
    print(
        f"Documento: {result['document_id']}  "
        f"chunk_size={result['chunk_size']} overlap={result['overlap']}"
    )
    print(
        f"  {result['chunk_count']} chunks de {pages_with_chunks} páginas com texto"
    )
    print(f"JSON salvo em: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
