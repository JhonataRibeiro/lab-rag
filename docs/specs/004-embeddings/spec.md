# SPEC 04 — Embeddings

> Status: **IMPLEMENTADA** (Sessão 04)
> Sessão: 04 — Embeddings · Conceito: texto → vetor (modelo multilíngue local)

## Objetivo

Criar um gerador local de embeddings: dado um texto em português, produzir um
vetor de dimensão conhecida e consistente, usando FastEmbed. Expor uma medida de
similaridade (cosseno) e demonstrar que uma pergunta fica mais próxima de um
trecho relacionado do que de um não relacionado. Sem indexação no Qdrant.

## Requisitos

### R1 — Modelo e dependência
- Nova dependência: `fastembed`.
- Modelo definido no ADR 0002, configurável em `app/config.py` via
  `EMBEDDING_MODEL` (default = `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`).
- Módulo `app/embeddings/embedder.py`.

### R2 — Geração de vetores
- Função que recebe uma lista de textos e devolve uma lista de vetores
  (`list[list[float]]`), um por texto, na mesma ordem.
- Carregamento do modelo **cacheado** (carrega uma vez por processo).
- Execução **local**; nenhum texto enviado a serviço externo.

### R3 — Dimensão conhecida e consistente
- Expor a dimensão do modelo programaticamente (ex.: `dimension()`).
- Todos os vetores gerados têm exatamente essa dimensão.

### R4 — Normalização
- Medir e registrar a norma L2 dos vetores. Para o modelo escolhido, espera-se
  `‖v‖ ≈ 1` (vetores normalizados) — validar essa expectativa.

### R5 — Similaridade
- Helper `cosine_similarity(a, b)` puro (sem depender do modelo), robusto a
  vetores não normalizados (normaliza internamente).

### R6 — Exploração por linha de comando
- CLI que recebe uma pergunta e alguns textos e imprime a similaridade de cosseno
  de cada texto com a pergunta, ordenada. Ex.:
  `uv run python -m app.embeddings.embedder "qual o valor da causa?" "atribui-se à causa o valor de..." "audiência remarcada para..."`

### R7 — Privacidade
- O download **único** dos pesos do modelo (fonte pública) **não** é envio de
  conteúdo dos autos; a inferência é local/offline após o cache.
- Testes que exercitam o modelo usam **apenas texto fictício**.

## Critérios de aceite

- [x] **CA1** — Gerar embeddings de N textos devolve N vetores, todos com a
      dimensão conhecida do modelo. (`test_dimension_count`)
- [x] **CA2** — Determinismo: o mesmo texto produz o mesmo vetor (dentro de tolerância). (`test_determinism`)
- [x] **CA3** — Normalização: `‖v‖ ≈ 1` (± tolerância). **Obtida por normalização
      L2 explícita** em `embed_texts` — o modelo não entrega vetores normalizados
      (ver ADR 0002). (`test_normalized`)
- [x] **CA4** — Ordenação semântica: `cosine(pergunta, trecho_relacionado) >
      cosine(pergunta, trecho_não_relacionado)`. (`test_semantic_order`)
- [x] **CA5** — `cosine_similarity` validado por teste puro (sem o modelo):
      vetores iguais → 1.0; ortogonais → 0.0. (`test_cosine_pure`)
- [x] **CA6** — Dimensão e nome do modelo acessíveis em runtime e registrados
      (config + ADR 0002). (`test_dimension_known`, `test_model_name`)
- [x] **CA7** — `pytest` passa: testes do helper puro sempre rodam; os testes do
      modelo (marker `model`) validam CA1–CA4 (a 1ª execução baixa o cache).
- [x] **CA8** — A CLI imprime as similaridades da pergunta contra os textos.

## Fora do escopo

- Indexação/persistência no Qdrant (Sessão 05).
- Embedar todos os chunks e salvar em disco (faz parte da ingestão da Sessão 05).
- Otimização de batch/GPU; prefixos de query/passage (só se trocarmos para e5).
- Comparar qualidade entre modelos (experimento futuro).

## Decisões

- **FastEmbed em CPU** e **MiniLM multilíngue (384d)** — ver ADR 0002 (leveza +
  simplicidade + privacidade; qualidade vs. e5-large fica para experimento).
- **Cosseno** como medida de similaridade (coerente com a distância Cosine que o
  Qdrant usará na Sessão 05).
- **Teste do modelo separado do teste do helper** — o helper puro roda offline e
  rápido; o teste do modelo depende do cache local.

## Experimentos propostos (após implementação aprovada)

1. **Pergunta vs. trechos:** uma pergunta real dos autos contra um trecho que a
   responde e outro irrelevante; observar os scores de cosseno.
2. **Paráfrase:** a mesma pergunta escrita de duas formas diferentes; verificar
   se ambas ficam próximas do mesmo trecho (robustez semântica).
