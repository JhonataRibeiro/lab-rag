# ADR 0002 — Modelo de embeddings multilíngue local (FastEmbed)

> Status: **ACEITA** (implementada na Sessão 04) · Sessão: 04 — Embeddings

## Contexto

Precisamos transformar texto em português (chunks dos autos e perguntas) em
vetores, localmente, sem enviar conteúdo para fora. A dimensão escolhida fica
"gravada em pedra" para a Sessão 05 (a coleção do Qdrant é criada com essa
dimensão). O hardware é uma máquina pessoal (CPU).

## Decisão (proposta)

Usar **FastEmbed** (ONNX, roda em CPU, sem PyTorch) com o modelo
**`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`** — **384 dimensões**,
multilíngue (inclui português), **sem necessidade de prefixos** de query/passagem.

> **Correção (Sessão 04): este modelo, neste backend, NÃO entrega vetores
> normalizados.** O FastEmbed faz mean-pooling sem normalização L2 — na prática
> as normas ficam em `‖v‖ ~ 3–5`. A premissa original ("vetores normalizados")
> estava errada. Decisão: **normalizar L2 explicitamente** em `embed_texts`, para
> que `‖v‖ = 1` valha de fato (coerente com cosseno e com a distância Cosine do
> Qdrant na Sessão 05). Ver `app/embeddings/embedder.py`.

O nome do modelo fica configurável em `app/config.py` (`EMBEDDING_MODEL`), para
trocar sem alterar código.

## Alternativas consideradas

- **`intfloat/multilingual-e5-large`** (1024 dims) — qualidade de recuperação
  geralmente superior, mas: ~3x mais pesado/lento em CPU, dimensão maior (índice
  maior) e **exige prefixos** `"query: "` / `"passage: "` (um passo extra fácil de
  esquecer). Forte candidato para um experimento futuro de qualidade.
- **`intfloat/multilingual-e5-small`** (384 dims) — meio-termo, mas também exige
  os prefixos e5.
- **Modelos só em inglês** (ex.: `bge-small-en`, `all-MiniLM-L6-v2`) —
  descartados: desempenho ruim em português.
- **API de embeddings na nuvem** (OpenAI, Cohere, Voyage) — descartado: violaria
  a privacidade (texto dos autos sairia da máquina).

## Consequências

- **Positivas:** leve e rápido em CPU; multilíngue; API simples (sem prefixos);
  dimensão modesta (384) → índice menor na Sessão 05; 100% local.
- **Normalização:** feita por nós em `embed_texts` (o modelo não a entrega). Como
  a distância Cosine do Qdrant também normaliza internamente, a recuperação
  funcionaria mesmo sem isso; normalizamos para ter a propriedade explícita e
  vetores unitários comparáveis.
- **Negativas / trade-offs:** qualidade de recuperação provavelmente abaixo do
  e5-large; trocar de modelo depois implica **reindexar** (dimensão diferente).
- **Privacidade:** o download **único** dos pesos é de um modelo público
  (HuggingFace). Não envia conteúdo dos autos. A inferência é local e offline
  após o cache.
