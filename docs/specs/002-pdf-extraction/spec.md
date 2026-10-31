# SPEC 02 — Leitura dos autos (extração de PDF)

> Status: **PROPOSTA (v2) — aguardando aprovação**
> Sessão: 02 — Leitura dos autos · Conceito: extração de PDF por página (PyMuPDF)
>
> v2: substitui o status binário (texto sim/não + threshold arbitrário) por
> sinais objetivos (`char_count`, `image_count`) e um status de 4 estados que
> trata explicitamente páginas **texto+imagem** (`mixed`). Ver "Decisões".

## Objetivo

Ler um PDF judicial local e extrair seu texto **página por página**, preservando
o `page_number`, medindo sinais objetivos por página (texto e imagens),
classificando cada página quanto à necessidade de OCR e salvando o resultado em
um JSON intermediário local. Sem chunking, embeddings ou busca.

## Requisitos

### R1 — Leitor de PDF
- Módulo `app/ingestion/pdf_reader.py` com uma função pública que recebe o caminho
  de um PDF e devolve uma estrutura com uma entrada por página.
- Usa **PyMuPDF** (`fitz`). Nova dependência em `pyproject.toml`: `pymupdf`.
- Tudo local; nenhum conteúdo enviado a serviço externo.

### R2 — Preservar a página
- `page_number` começa em **1** e é sequencial, sem buracos.
- A ordem das páginas no resultado é a ordem do documento.
- O total de páginas no resultado é igual ao total do PDF.

### R3 — Sinais objetivos por página
Cada página expõe medidas objetivas (sem threshold arbitrário):
- `char_count` — nº de caracteres do texto extraído (após `strip`).
- `image_count` — nº de imagens na página (`page.get_images()`).

### R4 — Status de extração (derivado dos sinais)
Status derivado de dois booleanos: `tem_texto = char_count > 0`,
`tem_imagem = image_count > 0`:

| tem_texto | tem_imagem | status |
|:---:|:---:|---|
| sim | não | `text` — página digital pura |
| não | sim | `needs_ocr` — imagem pura (escaneada) |
| sim | sim | `mixed` — tem texto **e** imagem; candidata a OCR |
| não | não | `empty` — página em branco |

- Não há limite mínimo configurável de caracteres; a única fronteira é a
  presença de texto (`> 0`).
- `mixed` é um **alerta**, não um veredito: sem rodar OCR não há como afirmar se
  a imagem carrega texto relevante ou é só logo/carimbo.

### R5 — Metadados do documento
- O resultado inclui: `document_id`, `source` (nome do arquivo), `page_count`,
  um `summary` com a contagem por status, e a lista `pages`.
- `document_id` default = nome-base do arquivo (stem), sobrescrevível por parâmetro.

### R6 — Saída JSON intermediária
- Função/CLI grava o JSON em `data/private/<document_id>.json` (pasta **ignorada** pelo Git).
- Estrutura do JSON:
  ```json
  {
    "document_id": "processo-123",
    "source": "processo-123.pdf",
    "page_count": 3,
    "summary": {"text": 1, "needs_ocr": 1, "mixed": 1, "empty": 0},
    "pages": [
      {"page_number": 1, "text": "...", "char_count": 1234, "image_count": 0, "status": "text"},
      {"page_number": 2, "text": "",    "char_count": 0,    "image_count": 1, "status": "needs_ocr"},
      {"page_number": 3, "text": "...", "char_count": 87,   "image_count": 2, "status": "mixed"}
    ]
  }
  ```

### R7 — Execução por linha de comando
- Forma simples de rodar sobre um PDF, ex.:
  `python -m app.ingestion.pdf_reader data/private/processo.pdf`
- Imprime o `summary` (quantas `text` / `needs_ocr` / `mixed` / `empty`) e grava o JSON.

### R8 — Privacidade
- Entrada e saída ficam em `data/private/` (ignorada pelo Git).
- Testes usam **apenas PDFs fictícios gerados em tempo de teste** — nunca conteúdo real.

## Critérios de aceite

- [ ] **CA1** — Dado um PDF, retorna uma entrada por página; `page_number` é
      1-based, sequencial, e `page_count` bate com o PDF.
- [ ] **CA2** — Página só com texto digital → `status: "text"`, `char_count > 0`, `image_count == 0`.
- [ ] **CA3** — Página só com imagem (sem texto) → `status: "needs_ocr"`, `char_count == 0`, `image_count > 0`.
- [ ] **CA4** — Página com texto **e** imagem → `status: "mixed"`.
- [ ] **CA5** — Página em branco (sem texto, sem imagem) → `status: "empty"`.
- [ ] **CA6** — O JSON é gravado em `data/private/<document_id>.json` com a estrutura de R6 (inclui `summary`).
- [ ] **CA7** — `pytest` passa: testes geram um PDF fictício cobrindo os 4 status
      e validam CA1–CA5, sem usar dados reais.
- [ ] **CA8** — A CLI roda sobre um PDF e imprime o `summary`.

## Fora do escopo

- Chunking, embeddings, indexação, busca, geração.
- OCR de fato (apenas **sinalizamos** páginas candidatas).
- Endpoint HTTP `/documents/upload` (continua planejado para depois).
- Medir *área* ocupada por imagens / distinguir logo de documento escaneado
  (fica como ideia de experimento, não entra na lógica de status).
- Extração de tabelas, layout rico ou ordem de leitura por colunas.

## Decisões

- **Sinais objetivos em vez de threshold:** um limite mínimo de caracteres é
  sempre arbitrário e erra nos dois sentidos. Medimos presença de texto (`>0`) e
  de imagens — fatos que o PyMuPDF fornece — e derivamos o status daí.
- **Status `mixed` (texto+imagem):** páginas com camada de texto **e** imagem
  podem ter conteúdo relevante só na imagem; marcá-las evita perda silenciosa.
- **Status é alerta, não veredito:** a decisão final de OCR depende de inspeção
  humana ou de uma etapa de OCR futura.

## Experimentos propostos (após implementação aprovada)

1. **Digital vs. escaneada vs. mista:** rodar sobre um PDF real que misture os
   três tipos; conferir o `summary` e inspecionar as páginas `mixed`.
2. **Área de imagem como sinal extra:** calcular a razão área-de-imagem / área-da-página
   e discutir se distinguir "logo pequeno" de "documento escaneado" melhoraria a
   classificação — sem alterar a lógica atual, só avaliando o trade-off.
