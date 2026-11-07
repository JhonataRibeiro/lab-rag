# RAG Lab — Processo Judicial

Laboratório educacional para aprender **Retrieval-Augmented Generation (RAG)** do zero, usando **Python, Docker, Qdrant, FastEmbed e Ollama**. O caso de uso é consultar, em linguagem natural, um **processo judicial pessoal em PDF**, recebendo respostas fundamentadas em trechos e páginas dos autos.

> **Objetivo do MVP:** importar um PDF, indexar seu conteúdo, fazer perguntas e receber respostas com referências verificáveis às páginas de origem.
>
> **Limite importante:** as respostas representam o conteúdo dos documentos importados, não necessariamente a situação atual no tribunal. O laboratório não substitui orientação jurídica.

## Princípios

- **Aprender, não digitar por horas:** IA pode gerar código; o aluno define o comportamento, executa testes, experimenta e explica os resultados.
- **Uma sessão = um conceito = uma SPEC = uma entrega verificável.**
- Sessões de aproximadamente **30–60 minutos**, sem obrigação de seguir um cronômetro rígido.
- **SDD (Spec-Driven Development):** requisitos e critérios de aceite antes da implementação.
- Sem LangChain, MCP, agentes ou interface web na primeira versão: aprender os componentes diretamente.
- **Privacidade por padrão:** PDFs reais, textos extraídos, logs sensíveis e dados vetoriais não devem ser publicados no Git nem enviados a provedores externos.

## Stack

| Responsabilidade | Tecnologia |
|---|---|
| Linguagem e API | Python 3.12 + FastAPI |
| Ambiente | Docker + Docker Compose |
| Extração de PDFs digitais | PyMuPDF |
| Embeddings locais | FastEmbed (modelo multilíngue compatível) |
| Armazenamento vetorial | Qdrant |
| LLM local | Ollama |
| Testes | Pytest |
| Especificações e decisões | Markdown (PRD, SPEC e ADR) |

> OCR é uma evolução opcional quando o PDF tiver páginas digitalizadas sem texto extraível.

## Arquitetura-alvo do MVP

```mermaid
flowchart TD
  PDF[PDF judicial local] --> EX[Extração por página]
  EX --> CH[Chunking + metadados]
  CH --> EM[Embeddings locais]
  EM --> Q[(Qdrant)]
  ASK[Pergunta do usuário] --> QE[Embedding da pergunta]
  QE --> Q
  Q --> R[Top-K: trechos e páginas]
  R --> PROMPT[Prompt com evidências]
  ASK --> PROMPT
  PROMPT --> LLM[Ollama]
  LLM --> ANS[Resposta com citações]
```

Metadados mínimos dos chunks: `document_id`, `page_number`, `chunk_id`, `text`. Preservar a referência à página original é obrigatório.

## Rotina de cada sessão

1. **Entender (5–10 min):** estudar o conceito da sessão.
2. **Especificar (5–10 min):** revisar uma SPEC curta com objetivo, requisitos, aceite e fora de escopo.
3. **Implementar com IA (15–25 min):** pedir código, testes e instruções de execução; inspecionar as partes essenciais.
4. **Experimentar (5–15 min):** alterar parâmetros, executar testes, comparar resultados.
5. **Registrar (2–5 min):** adicionar ao `LEARNING.md` o que aprendeu e as dúvidas restantes.

**Regra:** não avançar de sessão até demonstrar o critério de conclusão.

## Roadmap — 10 sessões

| # | Sessão | Aprendizado | Entregável | Conclusão verificável |
|---|---|---|---|---|
| 01 | Fundação | Docker, FastAPI e Qdrant | Infraestrutura mínima | API `/health` e dashboard Qdrant acessíveis |
| 02 | Leitura dos autos | Extração de PDF | JSON com texto por página | Cada página tem número, texto e status de extração |
| 03 | Chunking | Segmentação e overlap | Chunks com metadados | Chunk rastreável até documento e página |
| 04 | Embeddings | Texto → vetor | Gerador local de embeddings | Vetores consistentes, dimensão conhecida |
| 05 | Indexação | Coleções, pontos e payloads | Chunks no Qdrant | Indexação consultável, sem duplicatas na reingestão |
| 06 | Retrieval | Busca semântica | Endpoint `/search` | Pergunta retorna trechos, páginas e scores |
| 07 | Experimentos de busca | Top-K, chunk size, relevância | Relatório comparativo | Comparar pelo menos 3 configurações |
| 08 | Geração | Prompt, contexto e LLM | Integração com Ollama | Geração usando somente contexto recuperado |
| 09 | RAG completo | Recuperação + geração | Endpoint `/ask` | Pergunta produz resposta com fontes e páginas |
| 10 | Avaliação | Falhas e confiabilidade | Dataset de testes | Verificar recuperação e suporte das citações |

### Checklist por sessão

#### 01 — Fundação
- [x] Criar projeto Python, ambiente e dependências
- [x] Subir Qdrant com Docker Compose, vinculando a porta ao `127.0.0.1`
- [x] Criar `GET /health`
- [x] Validar API e dashboard; registrar os comandos no README

**Experimento:** parar o Qdrant e observar como a API trata indisponibilidade.

#### 02 — Leitura dos autos
- [x] Ler PDF com PyMuPDF
- [x] Extrair texto preservando `page_number`
- [x] Sinalizar páginas sem texto (possível OCR)
- [x] Salvar resultado intermediário local em JSON

**Experimento:** comparar uma página digital e uma página escaneada.

#### 03 — Chunking
- [x] Criar chunker configurável (`chunk_size`, `overlap`)
- [x] Preservar origem e página, inclusive em trechos longos
- [x] Gerar IDs estáveis
- [x] Testar a integridade do texto e os limites dos chunks

**Experimento:** comparar chunks de 300, 500 e 800 caracteres.

> **A revisitar — corte duro vs. snap em fronteira de palavra.** O MVP corta "duro"
> por caractere (pode partir palavras). Experimentar depois um corte que ajusta
> para o espaço/sentença mais próximo e **medir** a diferença com:
> - **Taxa de quebra de palavra** = (chunks cujo início ou fim cai no meio de uma
>   palavra) ÷ (total de chunks). Esperado: alto no corte duro, ≈0 no snap.
> - **Recall@K** (a partir da Sessão 10): mesma `chunk_size`/`overlap`, comparar
>   corte duro vs. snap no dataset de avaliação.
> - Efeito colateral do snap: variância no tamanho dos chunks (deixa de ser exato).

#### 04 — Embeddings
- [x] Selecionar e registrar modelo multilíngue
- [x] Gerar vetores localmente
- [x] Conferir dimensões e normalização conforme o modelo
- [x] Explorar similaridade entre perguntas e trechos

> **Achado da sessão — o modelo NÃO vem normalizado.** O ADR 0002 assumia
> `‖v‖ ≈ 1`, mas no FastEmbed este MiniLM faz mean-pooling sem normalização
> (`‖v‖ ~ 3–5`). Resolvido normalizando L2 em `embed_texts`. Funcionalmente a
> busca Cosine do Qdrant (Sessão 05) normaliza de novo — mas a propriedade agora
> é explícita. Ver ADR 0002 e `app/embeddings/embedder.py`.

**Experimento:** comparar uma pergunta com um texto semanticamente próximo e outro não relacionado.

#### 05 — Indexação no Qdrant
- [ ] Criar coleção com dimensão e distância compatíveis
- [ ] Persistir vetores e payloads (`document_id`, `page_number`, `chunk_id`, `text`)
- [ ] Implementar reindexação idempotente
- [ ] Inspecionar dados no dashboard

**Experimento:** ingerir o mesmo PDF duas vezes e conferir que não duplicou pontos.

#### 06 — Retrieval
- [ ] Gerar embedding da pergunta
- [ ] Consultar Qdrant com `top_k`
- [ ] Retornar trechos, páginas e scores
- [ ] Testar casos sem contexto relevante

**Experimento:** perguntar a mesma coisa usando palavras diferentes.

#### 07 — Experimentos de busca
- [ ] Comparar `top_k` = 3, 5 e 10
- [ ] Comparar ao menos 3 configurações de chunking
- [ ] Registrar casos de recuperação irrelevante
- [ ] Escolher configuração inicial com evidências

**Experimento:** observar se mais trechos aumentam ruído.

#### 08 — Geração com Ollama
- [ ] Subir Ollama localmente e instalar um modelo compatível com o hardware
- [ ] Criar prompt com instrução de usar somente evidências fornecidas
- [ ] Pedir indicação das fontes usadas
- [ ] Tratar falta de evidência sem inventar conteúdo

**Experimento:** fazer uma pergunta que o PDF não responde.

#### 09 — Perguntas e respostas completas
- [ ] Implementar `POST /ask`
- [ ] Conectar retrieval + prompt + Ollama
- [ ] Retornar resposta e referências a documento/página/trecho
- [ ] Verificar manualmente cada citação nos autos

**Experimento:** perguntar “Qual é a última decisão presente no PDF?” e conferir a página citada. **Não inferir a situação atual do processo apenas pelo PDF.**

#### 10 — Avaliação
- [ ] Criar 10–20 perguntas com evidências esperadas
- [ ] Medir se as páginas corretas estão entre as recuperadas (`Recall@K`)
- [ ] Conferir se cada afirmação relevante está sustentada por fontes
- [ ] Registrar falhas, hipóteses e melhorias

**Experimento:** repetir os testes com outro tamanho de chunk e comparar.

## Escopo do MVP

**Incluído:** um PDF por vez, PDF com texto digital, perguntas em português, busca vetorial e respostas com páginas verificáveis.

**Fora do escopo inicial:** OCR automático, consulta a sistemas do tribunal, cálculo de prazos, múltiplos processos, interface Next.js, autenticação multiusuário, busca híbrida, agentes e MCP.

## API-alvo

| Método | Endpoint | Função |
|---|---|---|
| `GET` | `/health` | Saúde da aplicação e dependências |
| `POST` | `/documents/upload` | Ingerir PDF local |
| `GET` | `/documents/{id}` | Consultar documento e ingestão |
| `POST` | `/search` | Obter trechos relevantes e suas páginas |
| `POST` | `/ask` | Gerar resposta usando fontes recuperadas |

> Esta é uma especificação-alvo. Os endpoints serão implementados gradualmente nas sessões.

## Estrutura planejada

```text
rag-lab/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── ingestion/
│   │   ├── pdf_reader.py
│   │   └── chunker.py
│   ├── embeddings/
│   │   └── embedder.py
│   ├── vectorstore/
│   │   └── qdrant_store.py
│   ├── retrieval/
│   │   └── retriever.py
│   └── generation/
│       └── generator.py
├── tests/
├── data/
│   ├── private/          # NUNCA commitar
│   └── samples/          # Somente dados fictícios
├── docs/
│   ├── prd.md
│   ├── adr/
│   └── specs/
│       ├── 001-foundation/
│       ├── 002-pdf-extraction/
│       ├── 003-chunking/
│       ├── 004-embeddings/
│       ├── 005-indexing/
│       ├── 006-retrieval/
│       ├── 007-search-experiments/
│       ├── 008-generation/
│       ├── 009-rag/
│       └── 010-evaluation/
├── LEARNING.md
├── .env.example
├── .gitignore
├── compose.yaml
├── pyproject.toml
└── README.md
```

### Estrutura mínima de uma SPEC

```markdown
# SPEC N — Título

## Objetivo
O que esta sessão entrega.

## Requisitos
Comportamentos necessários.

## Critérios de aceite
Como provar que está funcionando.

## Fora do escopo
O que não será feito agora.
```

Registrar **ADRs** apenas quando houver uma decisão relevante com alternativas e trade-offs (por exemplo, escolha do Qdrant ou do modelo de embeddings). Não criar documentação apenas por formalidade.

## Contrato de aprendizado com o agente de IA

Para cada sessão, solicitar que o agente:

1. Explique o conceito em linguagem objetiva, com exemplo.
2. Prepare a SPEC para aprovação **antes de escrever código**.
3. Implemente apenas a sessão aprovada, com testes automatizados.
4. Informe comandos exatos para executar, validar e depurar.
5. Explique as partes relevantes do código criado.
6. Proponha dois experimentos curtos.
7. Espere a validação do aluno antes de seguir.

### Prompt reutilizável

```text
Estamos desenvolvendo o RAG Lab usando SDD.
Leia o README, o PRD, as ADRs e a SPEC da sessão atual.
Primeiro, explique o conceito e proponha/atualize a SPEC com critérios de aceite.
Não implemente até eu aprovar.
Depois da aprovação, implemente apenas o escopo aprovado, adicione testes
 e me dê comandos para executar e validar.
Explique decisões, proponha dois experimentos e não avance automaticamente.
Preserve a privacidade dos documentos judiciais: não envie conteúdo a serviços externos.
```

## Segurança e privacidade

- Nunca commitar PDFs reais, textos extraídos, embeddings persistidos, credenciais ou relatórios com dados pessoais.
- Recomenda-se `.gitignore` para `data/private/`, `.env`, volumes locais e arquivos intermediários.
- Usar Ollama e embeddings locais para evitar chamadas de inferência externas.
- Manter Qdrant acessível somente na máquina local no laboratório; não expor a porta publicamente sem proteção.
- Usar dados fictícios em testes que serão publicados.
- Verificar citações e datas nos documentos originais. Identificar movimentações presentes nos autos não equivale a consultar o andamento oficial atualizado.

## Definição de pronto do laboratório

O projeto estará concluído quando o aluno conseguir:

- [ ] Ingerir um PDF judicial de texto digital.
- [ ] Rastrear cada chunk até a página de origem.
- [ ] Consultar vetores no Qdrant e explicar os scores.
- [ ] Fazer uma pergunta em português e recuperar evidências.
- [ ] Receber resposta gerada localmente com páginas e trechos verificáveis.
- [ ] Demonstrar resposta adequada quando não houver evidência.
- [ ] Explicar o fluxo completo: PDF → chunks → embeddings → Qdrant → retrieval → prompt → LLM.
- [ ] Reproduzir e comparar experimentos de chunking e `top_k`.

## Como executar — Sessão 01 (Fundação)

> Decisão do lab: **só o Qdrant sobe no Docker**; a **API FastAPI roda no host**
> (logs diretos e `--reload` para edição rápida). Ver `docs/specs/001-foundation/spec.md`.

### Pré-requisitos
- Docker + Docker Compose
- Python 3.12
- [uv](https://docs.astral.sh/uv/) (gerenciador de dependências)

### 1. Preparar ambiente Python
```bash
uv sync --extra test   # cria o .venv e instala deps (app + testes) a partir do uv.lock
cp .env.example .env    # ajuste se necessário
```
> Os comandos abaixo usam `uv run <cmd>`, que executa dentro do ambiente do
> projeto sem precisar ativar o venv manualmente.

### 2. Subir o Qdrant (dependência)
```bash
docker compose up -d
```
- Dashboard: http://127.0.0.1:6333/dashboard
- API REST do Qdrant: http://127.0.0.1:6333/
- Checagem rápida: `curl http://127.0.0.1:6333/healthz`

> A porta **6334** é gRPC (binário) — não abre no navegador. Use a **6333**.

### 3. Subir a API (o "start" do app)
```bash
uv run uvicorn app.main:app --reload --port 8000
```

### 4. Validar o /health
```bash
# Qdrant no ar -> 200 {"status":"ok","dependencies":{"qdrant":"ok"}}
curl -i http://127.0.0.1:8000/health
```

### 5. Rodar os testes (não exige Docker no ar)
```bash
uv run pytest
```

### Encerrar
```bash
docker compose down            # para o Qdrant (mantém o volume)
# Ctrl+C no terminal do uvicorn para parar a API
```

### Experimento da sessão — falha de dependência
```bash
docker compose stop qdrant
curl -i http://127.0.0.1:8000/health   # -> 503 {"status":"degraded",...}
docker compose start qdrant
curl -i http://127.0.0.1:8000/health   # -> volta a 200 {"status":"ok",...}
```

## Como executar — Sessão 02 (Leitura dos autos)

Extrai o texto de um PDF **por página**, mede sinais objetivos (`char_count`,
`image_count`) e classifica cada página em `text` / `needs_ocr` / `mixed` / `empty`.
Ver `docs/specs/002-pdf-extraction/spec.md`.

### Rodar sobre um PDF (seu, em data/private/)
```bash
# coloque o PDF em data/private/ (pasta ignorada pelo Git)
uv run python -m app.ingestion.pdf_reader data/private/processo.pdf
# opcional: definir um document_id
uv run python -m app.ingestion.pdf_reader data/private/processo.pdf meu-processo
```
Imprime o resumo por status e grava `data/private/<document_id>.json`.

### Testes (usam PDF fictício gerado em tempo de teste)
```bash
uv run pytest -q tests/test_pdf_reader.py
```

### Experimento da sessão — digital vs. escaneada vs. mista
Rode sobre um PDF real que misture páginas digitadas e escaneadas e inspecione o
`summary`; confira quais páginas vieram `mixed` (texto + imagem → candidatas a OCR).

## Como executar — Sessão 03 (Chunking)

Transforma a saída da Sessão 02 em **chunks** (pedaços com `chunk_size`/`overlap`
configuráveis), cada um rastreável até documento e página, com `chunk_id`
determinístico. Ver `docs/specs/003-chunking/spec.md` e `plan.md`.

### Rodar sobre o JSON da Sessão 02
```bash
uv run python -m app.ingestion.chunker data/private/processo.json --chunk-size 500 --overlap 50
```
Imprime o resumo e grava `data/private/<document_id>.chunks.json`.

### Testes (texto fictício em memória)
```bash
uv run pytest -q tests/test_chunker.py
```

### Experimento da sessão — tamanho do chunk
Gere com `--chunk-size` 300, 500 e 800 (overlap fixo) e compare o nº de chunks e
como as frases ficam cortadas. (Ver também o lembrete "corte duro vs. snap" no
checklist da Sessão 03.)

## Como executar — Sessão 04 (Embeddings)

Transforma texto em **vetores** (384 dims) com **FastEmbed** (ONNX, CPU, local),
expõe `cosine_similarity` e demonstra que uma pergunta fica mais próxima de um
trecho relacionado do que de um irrelevante. Sem Qdrant ainda.
Ver `docs/specs/004-embeddings/spec.md`, `plan.md` e ADR 0002.

> **1ª execução baixa os pesos do modelo** (modelo público do HuggingFace,
> centenas de MB) e guarda em cache — exige rede uma vez; depois roda offline.
> Isso **não** envia conteúdo dos autos para fora.

### Explorar similaridade pela CLI
```bash
uv run python -m app.embeddings.embedder "qual o valor da causa?" \
  "atribui-se à causa o valor de R\$ 10.000,00" \
  "a audiência foi remarcada para a próxima semana"
```
Imprime o modelo/dimensão e a similaridade de cosseno de cada texto com a
pergunta, ordenada do mais ao menos similar.

### Testes
```bash
uv run pytest -q tests/test_embedder.py            # tudo (baixa o cache na 1ª vez)
uv run pytest -q -m "not model"                     # só os rápidos (offline, sem o modelo)
```

### Experimento da sessão — próximo vs. não relacionado
Rode a CLI com uma pergunta real dos autos contra um trecho que a responde e
outro irrelevante; compare os scores. Depois escreva a **mesma** pergunta de duas
formas (paráfrase) e veja se ambas ficam próximas do mesmo trecho.

## Próximas sessões

Cada sessão tem sua SPEC em `docs/specs/NNN-*/spec.md` (o *quê* + aceite) e um
`plan.md` (o *como* + tarefas), ambos aprovados **antes** de qualquer
implementação (SDD). A próxima é a **Sessão 05 — Indexação no Qdrant** (persistir
os vetores de 384 dims numa coleção com distância Cosine).
