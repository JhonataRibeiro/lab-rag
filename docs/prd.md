# PRD — RAG Lab (Processo Judicial)

> Status: **PROPOSTA — aguardando aprovação**
> Documento de produto do laboratório. Deriva do `README.md`; em caso de
> conflito, o README é a fonte de verdade até este PRD ser aprovado.

## Problema

Consultar um processo judicial pessoal em PDF é lento e manual. Queremos
perguntar em linguagem natural e receber respostas **fundamentadas em trechos e
páginas dos autos**, sem depender de serviços externos e sem vazar dados
sensíveis.

## Usuário e contexto

Um aluno/desenvolvedor aprendendo RAG do zero, operando tudo localmente em uma
máquina pessoal. Caso de uso real: um PDF judicial próprio, com texto digital.

## Objetivos (MVP)

1. Ingerir um PDF judicial (texto digital) por vez.
2. Rastrear cada chunk até documento + página de origem.
3. Recuperar trechos relevantes por busca semântica, com scores.
4. Gerar resposta **apenas** com base no contexto recuperado, citando páginas.
5. Responder adequadamente quando não há evidência (não inventar).

## Não-objetivos (inicialmente)

OCR automático, consulta a sistemas do tribunal, cálculo de prazos, múltiplos
processos, interface web, multiusuário, busca híbrida, agentes e MCP.

## Requisitos de privacidade (transversais, obrigatórios)

- **Nada sai da máquina:** embeddings e LLM locais (FastEmbed + Ollama); zero
  inferência externa.
- **Nada sensível no Git:** PDFs, textos extraídos, vetores persistidos, `.env`
  e relatórios com dados pessoais ficam fora do versionamento.
- **Qdrant só em `127.0.0.1`** durante o laboratório.
- As respostas refletem o **conteúdo do PDF**, não o andamento oficial atual do
  processo. O lab não substitui orientação jurídica.

## Métricas de sucesso

- Fluxo completo demonstrável: PDF → chunks → embeddings → Qdrant → retrieval →
  prompt → LLM → resposta com páginas verificáveis.
- `Recall@K` medível em um dataset de 10–20 perguntas (Sessão 10).
- Cada afirmação relevante da resposta sustentada por uma fonte conferível.

## Roadmap

As 10 sessões e seus entregáveis estão no `README.md` (seção Roadmap). Cada
sessão tem uma SPEC própria em `docs/specs/NNN-*/spec.md`, aprovada antes de
qualquer implementação (SDD).

## Decisões arquiteturais

Registradas como ADRs em `docs/adr/` quando houver alternativas e trade-offs
relevantes (ex.: escolha do Qdrant, do modelo de embeddings, do modelo Ollama).
