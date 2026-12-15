# DevFlow AI

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org/)
[![CI](https://github.com/dyzlog/DevFlow-AI/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/dyzlog/DevFlow-AI/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/dyzlog/DevFlow-AI?label=release)](https://github.com/dyzlog/DevFlow-AI/releases)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[中文](README.md) | **English**

DevFlow AI is a **full-stack AI Agent workspace for GitHub pull request and issue collaboration**. It connects to and syncs GitHub repository data, analyzes issues, PR diffs, CI logs, project knowledge and local workspace code, and uses a conversational agent, multi-agent workflows, RAG Q&A and automated evaluation to return structured advice and **action drafts that require human confirmation**.

> In short: bring issue triage, PR review, CI debugging and project Q&A together in one traceable, verifiable AI workspace with clear safety boundaries.

[Project site](https://dyzlog.github.io/DevFlow-AI/) · [Changelog](CHANGELOG.md) · [Architecture docs](docs/architecture/system_design.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Table of Contents

- [Screenshots](#screenshots)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Usage](#usage)
- [Multi-Agent Workflow](#multi-agent-workflow)
- [RAG Knowledge Q&A](#rag-knowledge-qa)
- [ChatAgent RAGAS Evaluation](#chatagent-ragas-evaluation)
- [Repository Sync and Concurrency](#repository-sync-and-concurrency)
- [History Tool Result Micro-Compaction](#history-tool-result-micro-compaction)
- [Tests](#tests)
- [Project Structure](#project-structure)
- [Documentation](#documentation)
- [Contributing and Feedback](#contributing-and-feedback)
- [Security and Disclaimer](#security-and-disclaimer)
- [License](#license)

## Screenshots

| Home · Chat workspace | Knowledge base · RAG |
| --- | --- |
| ![Home chat workspace](docs/images/dashboard.png) | ![RAG knowledge base](docs/images/rag.png) |

| Issue analysis | ChatAgent RAGAS evaluation |
| --- | --- |
| ![Issue analysis](docs/images/issues.png) | ![Evaluation workbench](docs/images/evals.png) |

> Screenshots come from the local SQLite demo environment (see [Local demo mode](#local-demo-mode)) using built-in synthetic demo data, without connecting to a real GitHub repository.

## Features

- **GitHub repository sync**: sync issues, pull requests, PR files, review comments, workflow runs, jobs and logs, with explicit complete/partial/failed states.
- **Issue analysis**: classification, priority, complexity, suggested assignee, duplicate candidates and action items.
- **PR review**: summary, key changes, risks, checklist, testing suggestions and files that need attention.
- **CI debugging**: failure type, likely causes, investigation steps and related log context.
- **Agent chat**: `ChatAgent` uses native tool calling to combine workspace, memory, RAG, issue, PR, CI, weekly report and safety tools.
- **Multi-agent workflow review**: `WorkflowOrchestrator` runs a Planner → specialized Agents → Observer → Synthesis loop for PR readiness, blockers, priorities and cross-domain engineering decisions.
- **Skill Runtime**: selects `SKILL.md` by explicit user choice or trigger conditions, loading full instructions and limited resources only for the current task; records skill version, activation reason, instruction summary and validation checks in traces.
- **Workspace code tools**: safely list directories, read files and search checked-out code (`workspace.list_files`, `workspace.read_file`, `workspace.search_code`).
- **RAG Q&A**: document upload and parsing, hybrid retrieval, reranking, retrieval tests, Q&A studio, evidence generation and numbered citations; knowledge scope covers issue descriptions, PR descriptions and review comments, failed CI logs, project docs, uploaded knowledge and approved long-term memories.
- **Weekly reports and repository health analysis**: aggregate repository progress and check whether data is empty, sync is incomplete or stale (>24h).
- **Safe action drafts**: the AI does not directly modify external systems; it creates an `ActionDraft`, which is executed through the GitHub API (comments, issue creation, etc.) only after human confirmation.
- **Evaluation**: base evals cover issue classification, PR coverage, RAG hit rate, tool schema readiness and structured output validation; a fixed ChatAgent RAGAS suite checks retrieval and answer quality.

## Tech Stack

- **Backend**: Python 3.11+, FastAPI 0.115, Pydantic 2, SQLAlchemy 2, PostgreSQL + pgvector, Milvus 2.5, httpx, LangChain
- **Agent orchestration**: native tool calling, specialized analysis agents and a constrained centralized multi-agent workflow
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript (strict), Tailwind CSS, React Query
- **RAG**: Qwen3-Embedding-0.6B (local) or DashScope `text-embedding-v4`, `qwen3-rerank`, Milvus vector search + keyword hybrid retrieval
- **Evaluation**: Ragas 0.4 Collections API
- **Infrastructure**: Docker Compose, `.env` configuration, GitHub Actions CI, Dependabot

## Architecture

```mermaid
flowchart TD
    FE["Next.js frontend"] --> API["FastAPI backend"]
    API --> DB["PostgreSQL + pgvector"]
    API --> Milvus["Milvus vector store"]
    API --> GH["GitHub REST API"]
    API --> LLM["OpenAI-compatible LLM API"]
    API --> Conv["ChatAgent"]
    Conv --> Workflow["WorkflowOrchestrator"]
    Workflow --> Planner["Planner"]
    Workflow --> Observer["Observer"]
    Workflow --> Synthesis["Synthesis"]
    Conv --> Workspace["Workspace tools"]
    Conv --> Memory["Memory / RAG tools"]
    Conv --> Issue["Issue agent"]
    Conv --> PR["PR agent"]
    Conv --> CI["CI agent"]
    Conv --> Report["Report agent"]
    Conv --> Safety["Safety agent / action drafts"]
    Conv --> Skills["Skill registry"]
```

See [docs/architecture/agent_workflow.md](docs/architecture/agent_workflow.md) and [docs/architecture/system_design.md](docs/architecture/system_design.md) for details.

## Quick Start

### Requirements

- Python 3.11+
- Node.js 20+
- Docker and Docker Compose (for PostgreSQL, Milvus, etc.; not required for the local demo mode)
- Optional: an OpenAI-compatible LLM API (DeepSeek configuration is reused by default)

### 1. Clone and configure

```bash
git clone https://github.com/dyzlog/DevFlow-AI.git
cd DevFlow-AI
cp .env.example .env
```

Edit `.env` as needed: at minimum set `LLM_API_KEY` (chat and model analysis) and `GITHUB_TOKEN` (reading GitHub repositories; use a least-privilege Personal Access Token). Without a model, multi-agent workflows and evals explicitly record rule-based fallbacks or manual review instead of pretending model review completed.

### 2. Start dependencies

```bash
docker compose up -d postgres etcd minio milvus
```

### 3. Start the backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 4. Start the frontend

In a new terminal:

```bash
cd frontend
npm install
npm run dev
```

### URLs

| Service | URL |
| --- | --- |
| Backend | http://localhost:8000 |
| API docs (Swagger / OpenAPI) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |
| Frontend | http://localhost:3000 |

### Local demo mode

For a quick tour of the UI, structured data and heuristic fallback answers on Windows, run the SQLite demo script without Milvus or embedding models:

```powershell
.\scripts\start_rag.ps1
```

This requires `backend\.venv` with backend dependencies installed and `frontend\node_modules`. The script:

- uses SQLite (`.data/devflow-local-demo.db`) and disables Milvus;
- uses deterministic embeddings and heuristic reranking, and disables the `0.8` score threshold on the demo knowledge base;
- starts the backend at `127.0.0.1:8000` and the frontend at `127.0.0.1:3000`, seeded with the built-in demo repository `devflow-demo/devflow-sample-api` (3 issues, 1 PR, 2 workflow runs).

This mode validates pages, upload/parsing, relational storage, the keyword branch of hybrid retrieval and citation rendering, but vector retrieval reports `degraded` — it does **not** prove the full RAG pipeline works. To validate vector recall, hybrid retrieval and reindexing, start PostgreSQL, etcd, MinIO and Milvus as above. With `LLM_API_KEY` configured, `.\scripts\start_rag.ps1 -UseConfiguredLLM` enables model generation.

## Configuration

All settings live in `.env` at the repository root (template: [.env.example](.env.example)):

| Variable | Description | Default |
| --- | --- | --- |
| `DATABASE_URL` | Relational database connection URL | `postgresql+psycopg://devflow:devflow@localhost:5432/devflow` |
| `GITHUB_TOKEN` | GitHub access token (least privilege recommended) | empty |
| `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` | OpenAI-compatible model for chat and workflows | empty / `https://api.deepseek.com` / `deepseek-v4-pro` |
| `EMBEDDING_PROVIDER` | Embedding provider: `qwen_local`, `openai_compatible`, or `deterministic` (demo/tests only) | `qwen_local` |
| `EMBEDDING_MODEL` / `EMBEDDING_DIMENSIONS` | Embedding model and dimensions | `Qwen/Qwen3-Embedding-0.6B` / `1024` |
| `MILVUS_ENABLED` / `MILVUS_URI` | Enable Milvus and its address | `true` / `http://localhost:19530` |
| `RAG_RERANK_TOP_N` | Number of candidates kept after reranking | `24` |
| `RAGAS_ENABLED` | Enable RAGAS semantic evaluation | `true` |
| `RAGAS_*_MIN` | Pass thresholds for RAGAS metrics | see `.env.example` |
| `TOKEN_ENCRYPTION_KEY` | Key used to encrypt stored GitHub tokens (**must change in production**) | `change-me-in-local-dev` |
| `GITHUB_WEBHOOK_SECRET` | GitHub webhook signing secret (signature verification is on only when set) | empty |
| `AUTO_SYNC_ENABLED` / `AUTO_SYNC_INTERVAL_SECONDS` | Scheduled sync and interval (seconds) | `true` / `300` |
| `AUTO_SYNC_LIMIT` | Max main records per type in scheduled sync (empty = all pages) | unset |
| `WORKFLOW_SYNTHESIS_MODEL_ENABLED` / `WORKFLOW_REPLAN_MODEL_ENABLED` | Enable model narration / model replanning | `false` |
| `DEMO_MODE` | Demo mode switch | `false` |
| `NEXT_PUBLIC_API_BASE_URL` | Backend URL used by the frontend | `http://localhost:8000` |

See [.env.example](.env.example) for all options (context budgets, candidate ratios, eval thresholds, etc.). **Never commit a real `.env`, token or secret.**

## Usage

1. **Connect a repository**: on the Repositories page, connect your GitHub repository (e.g. `owner/repo`), select data sources and run sync.
2. **Sync data**: by default all paginated issues, PRs, CI runs, PR files, review comments and jobs are fetched; pass `limit` to cap main records per type.
3. **Issue analysis**: run analysis on a single issue to get classification, priority, complexity, suggested assignee, duplicate candidates and action items.
4. **PR review**: generate a review summary, key changes, risks, testing suggestions and a checklist.
5. **CI debugging**: analyze a failed workflow run for failure type, likely causes and investigation steps.
6. **Agent chat**: ask the agent to combine workspace code, RAG evidence, memory and structured data, or run multi-agent workflow reviews.
7. **Action drafts**: when external writes are needed, the agent only creates an `ActionDraft`; it executes via the GitHub API after human confirmation, records audit logs and supports reconciliation (`reconcile`) for uncertain outcomes.
8. **Knowledge Q&A**: upload documents, run retrieval tests, ask questions in the Q&A studio and inspect numbered citations.
9. **Evaluation**: run the fixed evaluation suite on the Evals page and inspect per-case traces, metrics and failure diagnostics.

## Multi-Agent Workflow

With `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` configured, the initial Planner uses the model and the Observer performs selective semantic review; synthesis and replanning default to rules. DeepSeek settings are reused by default. Never put real secrets in source, tests or release bundles.

- **Planner**: proposes structured task selections, dependencies and extra acceptance criteria from the user goal, handling negation and conditionals. The server validates allowed task types, target availability, missing dependencies, duplicates and cycles, then binds claims for the current repository. Keyword planning remains only as an explicitly marked fallback.
- **Limited replan**: first fills explicit gaps with rules; it may only append new tasks, keeping confirmed tasks and claims, and never reruns successful tasks. The model is not called by default; with `WORKFLOW_REPLAN_MODEL_ENABLED` it is tried only when rules did not append tasks. At most once by default, twice at most.
- **Observer**: first checks hard gates, task coverage, evidence gaps and manual confirmation. If rules already found an issue, no model call is added; otherwise it compares concrete contradictions among provided facts and does not audit external truth without sources. Every model finding must cite two different facts with verbatim text, and must not raise warnings merely because citations contain only locations, optional output is empty, or evidence count differs from citation count.
- **Observer limits and fallback**: default wait is 20s and output limit is 1800 tokens; the official DeepSeek endpoint uses non-thinking mode while other compatible endpoints do not receive DeepSeek-specific parameters. Model unavailability is recorded as `model_review` requiring human review — never disguised as a business conflict or as completed semantic review. Verbatim citation checks do not prove logical correctness, and confidence is not a calibrated probability.
- **Synthesis**: defaults to rule-based output preserving decisions, full summaries, findings and the five-section report, with no extra model call. `WORKFLOW_SYNTHESIS_MODEL_ENABLED` adds model narration constrained by citations and decision code; no mode can authorize merge, release or external writes.
- **Orchestrator**: schedules by dependency in code, handling concurrency, timeouts, result collection and replan counts; no model decides the execution mechanism.

Sources are distinguished as `llm` (valid model output), `rules` (rules by policy, not a failure) and `rules_fallback` (model failed/unavailable). Deliberate rule use does not increase `model_fallback_count`; the initial planning mode and final replan mode are stored separately.

Run offline regression in `backend`:

```bash
python -m pytest app/tests/test_workflow_models.py app/tests/test_workflow_orchestrator.py -q
```

Live model tests use isolated data, never touch real GitHub or write externally, but incur model costs. Configure `LLM_*` and set `DEVFLOW_RUN_LIVE_LLM=1`:

```bash
python -m pytest app/tests/test_workflow_live_models.py -v
```

They cover natural-language planning, semantic conflicts, rule replanning, and the full chain with a model Planner, real PR/CI analysis and rule synthesis. Offline `test_workflow_policy.py` additionally covers default policy, forged citations, timeout cancellation, field contracts and manual review on failure. None of this guarantees correctness for arbitrary natural language or production repositories.

## RAG Knowledge Q&A

The project ships a complete RAG pipeline: knowledge base wizard, document parsing, paragraph-aware chunking, embeddings, vector/keyword hybrid retrieval, reranking, retrieval tests, Q&A studio, context assembly, evidence-grounded generation and numbered citations. It supports TXT, Markdown, PDF, DOCX, JSON, CSV and log files; uploads are deduplicated per repository by SHA-256. Before background parsing, file content is verified again; if it differs from upload time, processing stops and asks for re-upload.

Chat uses **hybrid RAG**: `ContextAssembler` retrieves and injects evidence for the original question before calling ChatAgent; inside the reasoning loop the model may use `rag.search_similar_documents` as a tool to rewrite queries, retrieve more material and cross-check answers.

Not all private data is vectorized. Only unstructured, repeatedly reused knowledge that benefits from cross-source semantic recall goes into RAG; source code and configuration follow the current checkout and are retrieved via `workspace.search_code` and `workspace.read_file`; structured or derived data such as issue/PR/CI state fields, team members and weekly reports query the database/API directly. RAG returns candidate evidence; live state and current code must still be verified against authoritative sources.

If an earlier version still keeps old index scopes, call `POST /api/rag/{repo_id}/reindex` once per knowledge base. Rebuilding cleans historical vectors and old conversation documents within the new boundary; deploying code alone does not delete existing indexes.

The knowledge base defaults to `Qwen/Qwen3-Embedding-0.6B` and `qwen3-rerank`. Install `backend/requirements-local-embedding.txt` for local Qwen embeddings; configure `DASHSCOPE_API_KEY` and `RERANK_BASE_URL` to switch to DashScope `text-embedding-v4` and `qwen3-rerank`. Missing default embedding dependencies raise an explicit error instead of silently switching vector spaces; only the demo script explicitly selects deterministic embeddings.

RAG API:

```text
POST /api/rag/knowledge-bases
GET  /api/rag/knowledge-bases
GET  /api/rag/knowledge-bases/{repo_id}
POST /api/rag/knowledge-bases/{repo_id}/documents
POST /api/rag/knowledge-bases/{repo_id}/retrieval-tests
GET  /api/rag/{repo_id}/status
POST /api/rag/{repo_id}/search
POST /api/rag/{repo_id}/ask
POST /api/rag/{repo_id}/reindex
```

## ChatAgent RAGAS Evaluation

The project includes 5 fixed evaluation cases and 4 matching knowledge documents ([docs/datas/](docs/datas/README.md)). Check files from the repository root:

```powershell
python scripts/prepare_eval_data.py --check
```

Once the backend is ready, import knowledge with the backend virtualenv Python and verify the suite reports `ready=true`:

```powershell
.\backend\.venv\Scripts\python.exe scripts/prepare_eval_data.py --demo-repo
```

Use `--repo-id <repo-uuid>` for an existing repository. To submit and wait for results directly (real model and Judge calls incur cost):

```powershell
.\backend\.venv\Scripts\python.exe scripts/prepare_eval_data.py --demo-repo --run --output .data/eval-demo-result.json
```

After starting the app, open `http://127.0.0.1:3000/evals`, select the repository, fixed suite and Top-K, then click "Run fixed RAGAS evaluation". Evaluation runs the production ChatAgent and tools in an isolated session, collects pre-retrieval and agent re-retrieval evidence, then computes Context Precision, Context Recall, Faithfulness, Answer Relevancy and Agent Goal Accuracy using the Ragas 0.4 Collections API. Results store suite hash, thresholds, per-case tool traces, retrieval evidence, hard rules and failure diagnostics for baseline regression.

Judge defaults to `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL`; separate settings are available via `RAGAS_JUDGE_API_KEY`, `RAGAS_JUDGE_BASE_URL` and `RAGAS_JUDGE_MODEL`. The baseline lives in `docs/datas/evals/rag_cases.json` (suite ID `devflow-real-project-rag-baseline`); the suite loader verifies that referenced documents exist in the repository knowledge base.

```http
POST /api/evals/rag/run
Content-Type: application/json

{
  "repo_id": "<repository-uuid>",
  "run_judge": true,
  "top_k": 5,
  "suite_id": "devflow-real-project-rag-baseline"
}
```

The request immediately returns `queued` with an `eval_id`; ChatAgent and RAGAS run in the background. Poll `GET /api/evals/{eval_id}` for `result.progress`; the run finishes with `passed`, `failed`, `error` or `no_cases`. The web page polls automatically, and refreshing or leaving the page does not interrupt a submitted task.

Overall pass requires all hard rules and all five semantic metrics meeting their `RAGAS_*_MIN` thresholds (defaults: Context Precision ≥ 0.75, Context Recall ≥ 0.80, Faithfulness ≥ 0.90, Answer Relevancy ≥ 0.80, Agent Goal Accuracy ≥ 0.80, tool-call metrics ≥ 0.90). The page separates "execution status" from "quality status": low scores are quality failures, while Judge failures or missing metrics are incomplete evaluation and are never disguised as a quality verdict.

On failure you can:

- expand a case to inspect the actual answer, reference answer, retrieval sources, tool trace and actionable diagnostics;
- click "Retry abnormal scoring only" for Judge timeouts or missing metrics, reusing saved answers and evidence without rerunning ChatAgent;
- compare two results with the same suite hash, Ragas/Judge configuration and Top-K;
- generate a `create_issue` ActionDraft carrying failed cases, evidence and suggestions into manual confirmation — it is never written directly to GitHub.

See [fixed evaluation set guide](docs/datas/README.md) for details.

## Repository Sync and Concurrency

Manual sync on the repository page fetches all pages of issues, PRs, CI, PR files, review comments and jobs by default. `limit` on `POST /api/repos/{repo_id}/sync` caps main records per type; omit it or pass `null` for all pages; reaching the cap with more records marks the sync `partial`. Initial connection fetches only a small number of records; scheduled sync defaults to all pages and can be capped with `AUTO_SYNC_LIMIT`. All syncs report actual coverage.

Sync states:

- `completed`: all selected sources completed;
- `empty`: requests succeeded but returned nothing;
- `partial`: record cap or partial failure;
- `failed`: all selected primary endpoints failed;
- `skipped`: no data source selected.

`sources`, `errors` and `/sync-status` show coverage and failure reasons; failures keep existing details and do not update the last successful sync time. Repository health analysis checks empty data, incomplete sync and staleness over 24 hours; insufficient data is explicitly reported and the Observer blocks actionable conclusions. Old databases without verifiable sync records need a re-sync; after upgrading and restarting the backend, startup automatically adds the `repositories.sync_metadata` column while keeping existing data.

Manual, scheduled and script syncs for the same repository share a mutex; duplicate triggers return `409` with a clear message and are not queued in the database. PostgreSQL uses session-level advisory locks for multi-process support; SQLite demo mode only provides single-process exclusivity and should run with one backend process.

Sync first fetches selected primary records and details, then writes them in a worker thread with an independent Session and short transactions. Remote request failures keep existing details; publish failures roll back the whole batch. PostgreSQL write lock wait is capped at 5 seconds and single statements at 30 seconds; cancellation waits for in-flight database operations before releasing the mutex.

Each evaluation case uses a disposable copy of the repository's relational inputs, keeping source UUIDs and knowledge base config while excluding production chat history and other repositories. Agents, tools, memory retrieval and runtime writes use the copy; workspace files and vector recall still read existing sources, so external services are not frozen. Chat evidence is rebuilt per conversation and never deletes shared evidence of other conversations or repositories. Blocking operations in background evals and chat preparation never run on the API event loop.

Background tasks run inside the backend process and are **not a durable job queue**. Normal cancellation saves an interrupted state; if the process is killed, old evals may remain `queued/running` — confirm the old process has exited before resubmitting, and never treat stale state as a running task.

## History Tool Result Micro-Compaction

`MessageStore.context_projection()` builds a historical view from the `ChatSession` tool events linked to current active messages, compatible with legacy events in message metadata and standalone tool messages. `ContextAssembler` applies pressure-based micro-compaction first, then allocates the recent-history budget; original messages and sealed records are never rewritten or deleted.

Micro-compaction only handles recoverable long tool results outside the recent protection window, keeping source, call ID, relevant excerpts and read-back parameters. Ordinary assistant answers are never treated as tool results. Formal summaries and pressure estimation include tool results too, and tool records not retained before the summary boundary are never re-injected.

Run `python -m pytest app/tests/test_history_microcompact.py -q` in `backend` to verify normal and streaming cross-turn chat, protection rules, session isolation, summary boundaries, model-free micro-compaction and read-back of original records. Tests use scripted models and an in-memory database without paid model calls.

## Tests

Run offline tests in `backend`:

```bash
python -m pytest app/tests -q
```

Tests use in-memory/temporary SQLite by default and never touch real GitHub or paid models. Some tests are skipped by default:

- tests needing a dedicated PostgreSQL database: set `DEVFLOW_TEST_POSTGRES_URL` (tests create and clean up dedicated temporary schemas);
- tests needing a live model: set `DEVFLOW_RUN_LIVE_LLM=1` and configure `LLM_API_KEY`; model costs apply.

When running the full suite, do not globally set `MILVUS_ENABLED`, `RAG_LLM_ENABLED` or `RAGAS_ENABLED` to false: some tests assert the default-enabled behavior. If a local system proxy does not bypass localhost, set `NO_PROXY=127.0.0.1,localhost,::1`.

CI (GitHub Actions) runs on every push / PR to `main`:

- backend: Python 3.12, in-memory SQLite, `python -m pytest app/tests -q`;
- frontend: Node 20, `npm ci`, `npm run lint`, `npm run build`.

See [.github/workflows/ci.yml](.github/workflows/ci.yml).

## Project Structure

```text
DevFlow-AI/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI routes (repos / issues / pull-requests / workflow-runs / chat / rag / evals / ...)
│   │   ├── core/                # configuration, security, core modules
│   │   ├── db/                  # SQLAlchemy models and sessions
│   │   ├── mcp/                 # MCP integration
│   │   ├── schemas/             # Pydantic request/response models
│   │   ├── services/            # agents / evals / github / llm / rag / skills and other services
│   │   ├── skills/              # SKILL.md and resources per skill
│   │   └── tests/               # backend tests (pytest)
│   ├── requirements.txt
│   └── requirements-local-embedding.txt
├── frontend/                    # Next.js 15 App Router frontend
│   ├── app/                     # pages: chat / repos / issues / PRs / CI / workflow / RAG / evals / reports ...
│   ├── components/
│   └── lib/
├── scripts/                     # demo startup, seed data, eval data prep, sync scripts
├── docs/                        # architecture, API, evaluation data and screenshots
│   ├── architecture/
│   ├── api/
│   ├── datas/
│   └── images/
├── docker-compose.yml           # PostgreSQL + pgvector / etcd / MinIO / Milvus
├── .env.example
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
└── LICENSE
```

## Documentation

- [Changelog](CHANGELOG.md)
- [System design](docs/architecture/system_design.md)
- [Multi-agent workflow](docs/architecture/agent_workflow.md)
- [Security notes](docs/architecture/security.md) / [Security policy](SECURITY.md)
- [Database schema notes](docs/architecture/database_schema.md)
- [API overview](docs/api/openapi.md) (full OpenAPI at `http://localhost:8000/docs` while running)
- [Fixed evaluation set and knowledge](docs/datas/README.md)

## Contributing and Feedback

Issues, feature requests and pull requests are welcome! Before participating, read:

- [Contributing guide](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)

Never paste API keys, GitHub tokens or other secrets into public issues. Report security vulnerabilities through [GitHub private vulnerability reporting](https://github.com/dyzlog/DevFlow-AI/security/advisories/new).

## Security and Disclaimer

- This project is aimed at **local or controlled research/development collaboration environments**. It currently has no real account login or multi-tenant isolation; **do not expose an unhardened backend to the public internet**.
- AI-generated analysis, review comments, fix suggestions and evaluation verdicts are for reference only and may be wrong or incomplete. They **cannot replace human judgment, testing and code review**, nor should they be the sole basis for merge, release or authorization decisions.
- The AI does not modify external systems directly: external writes are stored as action drafts and executed through the GitHub API only after human confirmation. Use least-privilege tokens; read [SECURITY.md](SECURITY.md) before deployment and change `TOKEN_ENCRYPTION_KEY` and set `GITHUB_WEBHOOK_SECRET`.
- Built-in demo and evaluation data are synthetic and do not represent real business data. Follow applicable agreements and data-security requirements when using real repositories.
- Never commit secrets or personal sensitive data in issues, PRs, logs, screenshots or configuration files.

## License

Licensed under the [MIT License](LICENSE), Copyright (c) 2026 dyzlog.
