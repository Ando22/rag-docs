# DocsRAG

*Local-first documentation reasoning for engineers and AI coding agents.*

DocsRAG is an open-source, self-hostable platform for turning public technical documentation into a grounded reasoning layer. It crawls docs, extracts structured sections, indexes explanation-oriented content, links relevant code examples, and answers implementation-focused questions with citations using your own local setup and provider configuration.

Why now? In the era of AI-assisted coding, normal docs search and naive RAG are often not enough. Engineers and coding agents increasingly need answers that are specific, grounded, and actionable, not just related paragraphs retrieved from a large documentation site.

## The Idea

Engineers and AI coding tools often struggle to find the exact implementation guidance they need inside large documentation sites. The useful answer is usually buried across multiple pages, mixed with navigation noise, broad conceptual text, and code examples that are not well connected to the explanation around them.

DocsRAG turns public documentation into a structured reasoning layer. Instead of treating docs as one big text corpus, it separates explanation from examples, preserves section context, and builds a retrieval flow that is better suited for practical engineering questions.

## The Problem

Technical documentation is usually written for browsing, not for implementation-time reasoning.

- Docs are large, fragmented, and often spread across many pages.
- Engineers usually need exact implementation steps, not broad summaries.
- AI coding tools can hallucinate when the retrieved context is incomplete or too generic.
- Code examples and explanations are often present, but not tightly connected at retrieval time.
- Standard docs chatbots often return related pages rather than the exact section that answers the question.
- Naive RAG pipelines frequently treat every chunk the same, even when some chunks are explanation, some are reference, and some are raw examples.

## The Solution

DocsRAG is built as a staged documentation reasoning engine.

It crawls public technical docs, extracts structured sections, separates explanation blocks from code examples, and keeps those pieces linked by page and section context. When a question comes in, the system retrieves explanation-first context, adds only relevant code examples, checks whether the docs actually support the answer, and then generates a grounded response with citations.

The goal is not to be a generic chatbot over docs. The goal is to help engineers and AI agents answer implementation-oriented questions more reliably from official documentation.

## Why DocsRAG Is Different

- It is implementation-oriented, not just summary-oriented.
- It retrieves explanations first, then attaches code examples that actually help.
- It keeps code examples linked to the sections they came from.
- It uses an intent-aware retrieval pipeline rather than a single retrieval step.
- It includes support validation before answering, so the system can refuse unsupported claims.
- It is designed for both human developers and AI coding workflows.
- It is local-first and self-hostable, with bring-your-own-provider configuration.

## How It Works

The flow is designed to stay readable and inspectable:

1. A user adds a public documentation URL.
2. Docs are crawled with same-origin and crawl controls.
3. Markdown-like page content is extracted and parsed into structured sections.
4. Explanation blocks and code examples are stored separately, but linked by page and section context.
5. Explanation chunks are indexed for retrieval, while metadata and crawl state are persisted locally.
6. The user asks a question.
7. Intent analysis and query planning determine what kind of answer is needed.
8. Candidate explanation chunks are retrieved and reranked.
9. Support validation checks whether the documentation actually answers the question.
10. Relevant code examples are attached when they improve the answer.
11. A final grounded answer is composed with citations.

```text
Public docs URL
      |
      v
[ Crawl + Extract ]
      |
      v
[ Structured sections ]
      |
      +--> explanation chunks ----> Chroma index
      |
      +--> linked code examples --> local metadata
                                      |
Question -----------------------------+
      |
      v
[ Intent analysis + query planning ]
      |
      v
[ Retrieval + reranking ]
      |
      v
[ Support validation ]
      |
      v
[ Answer composition with citations + relevant examples ]
```

## Architecture / Approach

DocsRAG uses a staged backend pipeline rather than a single "retrieve and prompt" step.

- Ingestion is responsible for crawling public docs, extracting text, parsing sections, and building linked explanation and code-example records.
- Retrieval focuses on explanation chunks first, because those are usually the most reliable source for procedural answers.
- Query planning and reranking use question intent, entities, and procedural signals to improve retrieval quality.
- Code example selection is handled separately so the answer only includes examples that are relevant to the question.
- Support validation checks whether the retrieved documentation directly supports the requested task before the answer is returned.
- Answer composition produces explanation-first responses with citations and optionally linked implementation steps and examples.

This separation is important. It makes the system easier to inspect, improve, and adapt for both human-facing UI flows and future agent tooling.

## Tech Stack

The current repository is a monorepo with a local frontend and backend:

- **Next.js 15 + React 19** power the web UI for ingestion, questioning, status, citations, and answer display.
- **FastAPI** provides the backend API for ingestion, asking questions, streaming answers, status, and reset operations.
- **Poetry** manages the Python backend environment and CLI packaging.
- **Typer** powers the backend CLI for ingesting docs, asking questions, serving the API, checking status, and reset flows.
- **Chroma** stores vector indexes for explanation-oriented retrieval.
- **SQLite + SQLAlchemy** persist local metadata such as docsets, pages, ingestion runs, and provider-related state.
- **Trafilatura** handles primary content extraction from public documentation pages.
- **BeautifulSoup** supports HTML parsing and structured section/code extraction.
- **OpenAI-compatible LLM and embedding providers** supply embeddings and answer generation while letting users bring their own keys and model choices.
- **Uvicorn** runs the FastAPI application in development and local deployment scenarios.
- **Tailwind CSS + Radix UI** support the frontend UI layer.
- **Docker Compose** provides an optional local container-based development path.
- **Pytest, Ruff, Black, ESLint, and GitHub Actions CI** provide the current testing and quality baseline.

## Local-First Philosophy

DocsRAG is designed to run locally.

You can clone the repository, configure your own providers, and run the full stack on your machine without depending on a hosted DocsRAG service. The project is built around bring-your-own API keys and provider configuration, so you control the models, the storage, and the runtime environment.

This matters for engineering workflows. Local-first tools are easier to inspect, easier to extend, and easier to trust when they are being used inside real implementation work.

## Why It Is Useful for Engineers and AI Coding Agents

For engineers, DocsRAG helps turn large documentation sets into something closer to an implementation assistant. It is useful when you need the practical meaning of a docs section, the exact flow for setting something up, or the most relevant example tied to the explanation that justifies it.

For AI coding agents, the value is grounded context. Instead of relying on partial memory or weak retrieval, an agent can use DocsRAG to pull supportable answers from official docs, cite them, and reduce the chance of inventing steps that are not actually documented.

This is especially useful for AI-assisted coding, vibe coding, internal tooling experiments, and any workflow where the gap between "related docs" and "actionable implementation guidance" matters.

## Use Cases

- "How do I implement Stripe webhook verification?"
- "How do I configure FastAPI background tasks?"
- "How do I rotate API keys?"
- "What does this docs section mean in practical terms?"
- "Which official example is most relevant to this setup flow?"

## Who This Is For

- Engineers working from public technical documentation
- Developer tools users who want grounded answers instead of loose summaries
- AI coding workflows that need reliable documentation retrieval
- Coding assistants and agentic tooling experiments
- Open-source contributors building better developer infrastructure
- Teams that want self-hostable, citation-backed documentation answers

## Repository Layout

```text
DocsRAG/
├── backend/              FastAPI app, CLI, ingestion, retrieval, pipeline, tests
├── frontend/             Next.js app
├── docker-compose.yml    Optional local container workflow
├── Makefile              Common development commands
└── README.md
```

## Setup

DocsRAG currently uses a monorepo with separate frontend and backend apps.

### 1. Clone the repository

```bash
git clone git@github.com:Ando22/rag-docs.git
cd rag-docs
```

### 2. Configure environment variables

Copy the example env file at the repository root:

```bash
cp .env.example .env
```

Then set the values you want to use. At minimum, you will usually want to configure:

- `OPENAI_API_KEY`
- `DOCSRAG_LLM_PROVIDER`
- `DOCSRAG_LLM_MODEL`
- `DOCSRAG_EMBEDDING_PROVIDER`
- `DOCSRAG_EMBEDDING_MODEL`
- `NEXT_PUBLIC_API_URL`

By default, DocsRAG uses local SQLite and local Chroma persistence directories.

### 3. Install backend dependencies

```bash
cd backend
poetry install
cd ..
```

### 4. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 5. Run the backend

```bash
make backend-dev
```

This starts the FastAPI server via the DocsRAG CLI.

### 6. Run the frontend

In a second terminal:

```bash
make frontend-dev
```

The frontend runs on `http://localhost:3000` by default, and the backend runs on `http://localhost:8000` by default.

### 7. Optional: run with Docker Compose

```bash
make dev
```

## CLI and API

The backend already includes both a CLI and HTTP API.

Example CLI usage:

```bash
cd backend
poetry run docsrag ingest https://fastapi.tiangolo.com/
poetry run docsrag ask "How do I declare a query parameter?" --docset https://fastapi.tiangolo.com/
poetry run docsrag chat --docset https://fastapi.tiangolo.com/
poetry run docsrag status
poetry run docsrag reset
poetry run docsrag serve --reload
```

Current API surface includes:

- `POST /api/ingest`
- `POST /api/ask`
- `POST /api/ask/stream`
- `GET /api/status`
- `GET /api/health`
- `POST /api/reset`

OpenAPI docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

## Contribution Invitation

Contributions are welcome.

If you want to help, useful areas include:

- retrieval improvements
- parser and section-structure improvements
- better explanation/code-example linkage
- provider support and configuration profiles
- UI and UX improvements
- MCP integration and agent-facing interfaces
- tests, fixtures, and documentation quality

Issues, discussions, and pull requests are all useful. If you are exploring the project for the first time, small improvements to docs, test coverage, or retrieval debugging are good places to start.

## Progress Checklist

The repository already has a solid foundation, but the project is still early. The checklist below is intentionally conservative.

### Core platform

- [x] Monorepo structure
- [x] Local frontend + backend
- [x] FastAPI API and Typer CLI
- [x] Public documentation ingestion
- [x] Local metadata persistence
- [x] Vector indexing with Chroma
- [x] Basic ask flow with citations
- [x] Structured section parsing
- [x] Separate explanation and code-example handling
- [ ] More robust parsing across inconsistent docs layouts
- [ ] Stronger multi-page reasoning and synthesis

### Retrieval quality

- [x] Intent analysis
- [x] Query planning
- [x] Retrieval reranking
- [x] Support validation before answering
- [x] Initial code-example filtering and selection
- [ ] Better lexical and hybrid reranking
- [ ] Stronger code-example relevance scoring
- [ ] Retrieval evaluation benchmarks and fixtures
- [ ] Better handling for ambiguous or underspecified questions

### UX

- [x] Basic web UI
- [x] Ingest and ask workflow
- [x] Answer and citation display
- [x] Settings/status surface
- [ ] Better code display and comparison views
- [ ] Expanded debug and retrieval inspection panel
- [ ] First-run onboarding/setup flow
- [ ] Sharper docset management UX

### Agent / MCP readiness

- [ ] MCP `ask_docs` interface
- [ ] Structured tool output modes for agents
- [ ] Agent-oriented answer mode
- [ ] Better streaming/tool-call ergonomics
- [ ] CLI runner flows for coding-agent pipelines

### Open-source polish

- [x] MIT license
- [x] CI for backend and frontend
- [x] Environment template
- [ ] Better end-to-end examples
- [ ] Architecture docs
- [ ] Dedicated contribution guide
- [ ] More test coverage and fixtures

## Roadmap / Next Steps

Near-term directions for the project include:

- improved structured parsing for inconsistent public docs
- better retrieval and reranking quality
- stronger code-example selection and explanation/example linking
- MCP support for AI coding tools
- a more agent-friendly CLI runner and structured output mode
- multi-doc and cross-doc reasoning
- better provider profiles and local configuration ergonomics
- improved debugging, evaluation, and benchmark workflows

## License

MIT. See [LICENSE](./LICENSE).
