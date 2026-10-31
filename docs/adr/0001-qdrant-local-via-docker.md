# ADR 0001 — Qdrant local via Docker Compose como armazenamento vetorial

> Status: **PROPOSTA — aguardando aprovação** · Sessão: 01 — Fundação

## Contexto

O RAG Lab precisa armazenar e consultar embeddings do processo judicial. Os
dados são sensíveis e não podem sair da máquina. O ambiente deve ser
reproduzível e fácil de subir/derrubar durante sessões curtas de laboratório.

## Decisão

Usar **Qdrant** rodando **localmente via Docker Compose**, com as portas
vinculadas a `127.0.0.1` e persistência em volume local (fora do Git).

## Alternativas consideradas

- **FAISS / Chroma embutidos no processo Python** — mais simples de iniciar, mas
  perdem o objetivo didático de operar um serviço vetorial real, dashboard e
  payloads/metadados consultáveis; health check de dependência externa fica
  artificial.
- **Serviço vetorial gerenciado na nuvem (ex.: Qdrant Cloud, Pinecone)** —
  descartado: violaria o requisito de privacidade (dados sairiam da máquina) e
  adicionaria dependência de rede/credenciais.
- **pgvector (Postgres)** — viável, mas adiciona SQL ao escopo e desvia do foco
  em busca vetorial pura nesta fase do aprendizado.

## Consequências

- **Positivas:** isolamento e reprodutibilidade; dashboard para inspeção visual;
  payloads/metadados ricos (document_id, page_number, chunk_id); dados nunca
  deixam a máquina; prepara o conceito de health check de dependência (Sessão 01).
- **Negativas / trade-offs:** exige Docker instalado; o volume local precisa ser
  explicitamente ignorado no Git para não vazar vetores derivados dos autos.
