# DevFlow AI

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org/)
[![CI](https://github.com/dyzlog/DevFlow-AI/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/dyzlog/DevFlow-AI/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/dyzlog/DevFlow-AI?label=release)](https://github.com/dyzlog/DevFlow-AI/releases)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**中文** | [English](README.en.md)

DevFlow AI 是一个面向 GitHub PR / Issue 研发协作的**全栈 AI Agent 工作台**。系统连接并同步 GitHub 仓库数据，分析 Issue、PR diff、CI 日志、项目知识库和本地工作区代码，并通过对话 Agent、多 Agent 工作流、RAG 知识问答与自动化评测，返回结构化建议与**需要人工确认的操作草稿**。

> 一句话：把「看 Issue、审 PR、查 CI、问项目知识」这些零散的研发协作动作，交给一个可追溯、可验证、有安全边界的 AI 工作台。

[项目主页](https://dyzlog.github.io/DevFlow-AI/) · [更新日志](CHANGELOG.md) · [架构文档](docs/architecture/system_design.md) · [贡献指南](CONTRIBUTING.md) · [安全策略](SECURITY.md)

## 目录

- [界面预览](#界面预览)
- [核心功能](#核心功能)
- [技术栈](#技术栈)
- [架构概览](#架构概览)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [使用指南](#使用指南)
- [多 Agent 工作流](#多-agent-工作流)
- [RAG 知识问答系统](#rag-知识问答系统)
- [ChatAgent RAGAS 评测](#chatagent-ragas-评测)
- [仓库同步与并发控制](#仓库同步与并发控制)
- [历史工具结果微压缩](#历史工具结果微压缩)
- [测试](#测试)
- [项目结构](#项目结构)
- [文档](#文档)
- [贡献与反馈](#贡献与反馈)
- [安全与免责声明](#安全与免责声明)
- [许可证](#许可证)

## 界面预览

| 首页 · 对话工作台 | 知识库 · RAG |
| --- | --- |
| ![首页对话工作台](docs/images/dashboard.png) | ![RAG 知识库](docs/images/rag.png) |

| Issue 分析 | ChatAgent RAGAS 评测 |
| --- | --- |
| ![Issue 分析](docs/images/issues.png) | ![评测工作台](docs/images/evals.png) |

> 截图来自本地 SQLite 演示环境（见 [本地演示模式](#本地演示模式)），使用内置合成演示数据，不连接真实 GitHub 仓库。

## 核心功能

- **GitHub 仓库同步**：连接并同步仓库的 Issue、Pull Request、PR 文件、Review 评论、Workflow Run、Job 与日志，区分完整、部分与失败状态。
- **Issue 分析**：自动分类、优先级、复杂度、推荐负责人、重复候选和行动项。
- **PR 审查**：生成摘要、关键变更、风险点、检查清单、测试建议和需要重点关注的文件。
- **CI 排障**：定位失败类型、可能原因、排查步骤和相关日志上下文。
- **Agent 对话**：`ChatAgent` 使用原生工具调用，串联工作区、记忆、RAG、Issue、PR、CI、周报与安全工具。
- **多 Agent 工作流审查**：`WorkflowOrchestrator` 构建 Planner → 专用 Agent → Observer → Synthesis 闭环，用于 PR 就绪度、阻塞项、优先级与跨领域工程决策。
- **Skill Runtime**：按用户显式指定或触发条件选择 `SKILL.md`，只向当前任务加载完整指令与受限资源；显式 Skill 校验允许的工具；专用 Agent 分别加载自己的 Skill，并把版本、激活原因、指令摘要和执行校验写入 trace。
- **工作区代码工具**：安全地列出目录、读取文件与搜索本地检出代码（`workspace.list_files`、`workspace.read_file`、`workspace.search_code`）。
- **RAG 知识问答**：支持文档上传解析、混合检索、重排、召回测试、问答工作室、证据生成与编号引用；知识范围聚焦 Issue 描述、PR 说明与 Review 评论、失败 CI 日志、项目文档、上传知识与已批准的长期记忆。
- **工程周报与仓库健康分析**：聚合仓库进展，检查数据是否为空、同步是否完整以及是否超过 24 小时。
- **安全操作草稿**：AI 不直接改动外部系统，只生成 `ActionDraft`；经人工确认后才可调用 GitHub API 执行（评论 / 创建 Issue 等）。
- **评测体系**：基础 Eval 覆盖 Issue 分类、PR 覆盖度、RAG 命中率、工具 schema 就绪度和结构化输出校验；ChatAgent 固定 RAGAS 评测集检查检索与回答质量。

## 技术栈

- **后端**：Python 3.11+、FastAPI 0.115、Pydantic 2、SQLAlchemy 2、PostgreSQL + pgvector、Milvus 2.5、httpx、LangChain
- **Agent 编排**：原生工具调用 + 专用分析 Agent + 受约束的中心化多 Agent 工作流
- **前端**：Next.js 15（App Router）、React 19、TypeScript（strict）、Tailwind CSS、React Query
- **RAG**：Qwen3-Embedding-0.6B（本地）或百炼 `text-embedding-v4`、`qwen3-rerank`、Milvus 向量检索 + 关键词混合检索
- **评测**：Ragas 0.4 Collections API
- **基础设施**：Docker Compose、`.env` 配置、GitHub Actions CI、Dependabot

## 架构概览

```mermaid
flowchart TD
    FE["Next.js 前端"] --> API["FastAPI 后端"]
    API --> DB["PostgreSQL + pgvector"]
    API --> Milvus["Milvus 向量库"]
    API --> GH["GitHub REST API"]
    API --> LLM["OpenAI 兼容 LLM API"]
    API --> Conv["对话 Agent (ChatAgent)"]
    Conv --> Workflow["工作流编排器 WorkflowOrchestrator"]
    Workflow --> Planner["规划 Agent (Planner)"]
    Workflow --> Observer["观察 Agent (Observer)"]
    Workflow --> Synthesis["综合 Agent (Synthesis)"]
    Conv --> Workspace["工作区工具"]
    Conv --> Memory["记忆 / RAG 工具"]
    Conv --> Issue["Issue 分析 Agent"]
    Conv --> PR["PR 审查 Agent"]
    Conv --> CI["CI 排障 Agent"]
    Conv --> Report["周报 Agent"]
    Conv --> Safety["安全 Agent / 操作草稿"]
    Conv --> Skills["Skill 注册中心"]
```

更详细的说明见 [docs/architecture/agent_workflow.md](docs/architecture/agent_workflow.md) 与 [docs/architecture/system_design.md](docs/architecture/system_design.md)。

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 20+
- Docker 与 Docker Compose（用于 PostgreSQL、Milvus 等依赖；本地演示模式可不启动）
- 可选：一个兼容 OpenAI 的 LLM API（默认复用 DeepSeek 配置）

### 1. 获取代码与配置

```bash
git clone https://github.com/dyzlog/DevFlow-AI.git
cd DevFlow-AI
cp .env.example .env
```

按需编辑 `.env`：至少配置 `LLM_API_KEY`（对话与模型分析）以及 `GITHUB_TOKEN`（读取 GitHub 仓库；建议使用最小权限的 Personal Access Token）。未配置模型时，多 Agent 工作流与评测会明确标记为规则降级或等待人工复核，不会伪装成已完成模型检查。

### 2. 启动依赖服务

```bash
docker compose up -d postgres etcd minio milvus
```

### 3. 启动后端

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

### 4. 启动前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

### 访问地址

| 服务 | 地址 |
| --- | --- |
| 后端 | http://localhost:8000 |
| API 文档（Swagger / OpenAPI） | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/health |
| 前端 | http://localhost:3000 |

### 本地演示模式

如果只想快速体验页面、结构化数据和启发式兜底回答，Windows 下可以使用 SQLite 演示脚本，无需 Milvus 与向量模型：

```powershell
.\scripts\start_rag.ps1
```

前提是已创建 `backend\.venv` 并安装后端依赖，且 `frontend` 已执行 `npm install`。脚本会：

- 使用 SQLite（`.data/devflow-local-demo.db`）并关闭 Milvus；
- 使用 deterministic embedding 与启发式重排，停用演示知识库的 `0.8` 分数阈值；
- 启动后端 `127.0.0.1:8000` 与前端 `127.0.0.1:3000`，并写入内置演示仓库 `devflow-demo/devflow-sample-api`（3 个 Issue、1 个 PR、2 个 Workflow Run）。

该模式可验证页面、上传解析、关系库存储、Hybrid 的关键词分支与引用展示，但向量检索状态会明确显示 `degraded`，**不能用来证明完整 RAG 已经跑通**。要验证向量召回、混合检索与重建索引，请按上面的步骤启动 PostgreSQL、etcd、MinIO 与 Milvus。已配置 `LLM_API_KEY` 时，可使用 `.\scripts\start_rag.ps1 -UseConfiguredLLM` 启用模型生成。

## 配置说明

所有配置集中在根目录 `.env`（模板见 [.env.example](.env.example)），常用变量如下：

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `DATABASE_URL` | 关系数据库连接串 | `postgresql+psycopg://devflow:devflow@localhost:5432/devflow` |
| `GITHUB_TOKEN` | GitHub 访问 Token（建议最小权限） | 空 |
| `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` | 对话与工作流使用的 OpenAI 兼容模型配置 | 空 / `https://api.deepseek.com` / `deepseek-v4-pro` |
| `EMBEDDING_PROVIDER` | Embedding 提供方：`qwen_local` / `openai_compatible` / `deterministic`（仅演示与测试） | `qwen_local` |
| `EMBEDDING_MODEL` / `EMBEDDING_DIMENSIONS` | Embedding 模型与维度 | `Qwen/Qwen3-Embedding-0.6B` / `1024` |
| `MILVUS_ENABLED` / `MILVUS_URI` | 是否启用 Milvus 及连接地址 | `true` / `http://localhost:19530` |
| `RAG_RERANK_TOP_N` | 重排保留的候选数量 | `24` |
| `RAGAS_ENABLED` | 是否启用 RAGAS 语义评测 | `true` |
| `RAGAS_*_MIN` | 各项 RAGAS 指标通过阈值 | 见 `.env.example` |
| `TOKEN_ENCRYPTION_KEY` | 加密存储的 GitHub Token 所用密钥（**生产必须修改**） | `change-me-in-local-dev` |
| `GITHUB_WEBHOOK_SECRET` | GitHub Webhook 验签密钥（设置后才会校验签名） | 空 |
| `AUTO_SYNC_ENABLED` / `AUTO_SYNC_INTERVAL_SECONDS` | 定时同步仓库与间隔（秒） | `true` / `300` |
| `AUTO_SYNC_LIMIT` | 定时同步每类主记录上限（留空为全部分页） | 未启用 |
| `WORKFLOW_SYNTHESIS_MODEL_ENABLED` / `WORKFLOW_REPLAN_MODEL_ENABLED` | 是否启用模型综合叙述 / 模型重规划 | `false` |
| `DEMO_MODE` | 演示模式开关 | `false` |
| `NEXT_PUBLIC_API_BASE_URL` | 前端访问的后端地址 | `http://localhost:8000` |

完整配置项（上下文预算、候选比例、评测阈值等）见 [.env.example](.env.example)。**不要把真实 `.env`、Token 或密钥提交到仓库。**

## 使用指南

1. **连接仓库**：在「仓库」页面连接你的 GitHub 仓库（如 `owner/repo`），按需选择要同步的数据源并执行同步。
2. **同步数据**：默认读取 Issue、PR、CI 以及 PR 文件、Review 评论、Job 的全部分页；也可传入 `limit` 限制每类主记录数量。
3. **Issue 分析**：对单个 Issue 运行分析，获得分类、优先级、复杂度、负责人建议、重复候选和行动项。
4. **PR 审查**：对 PR 生成审查摘要、关键变更、风险、测试建议与检查清单。
5. **CI 排障**：对失败的 Workflow Run 分析失败类型、可能原因和排查步骤。
6. **对话 Agent**：在首页对话中让 Agent 结合工作区代码、RAG 证据、记忆与结构化数据回答问题，或执行多 Agent 工作流审查。
7. **操作草稿**：需要对外写入时，Agent 只生成 `ActionDraft`；人工确认后才通过 GitHub API 执行，并记录审计日志、支持不确定结果的核对（`reconcile`）。
8. **知识库问答**：在「知识库」页面上传文档、运行召回测试、在问答工作室提问并查看编号引用。
9. **评测**：在「评测」页面运行固定评测集，查看逐题轨迹、指标与失败诊断。

## 多 Agent 工作流

配置 `LLM_API_KEY`、`LLM_BASE_URL` 和 `LLM_MODEL` 后，初始 Planner 使用模型，Observer 按需做局部语义复核；综合与重规划默认优先采用规则。默认复用 DeepSeek 配置。不要把真实密钥写入源码、测试或发布包。

- **Planner**：根据用户目标提出结构化任务选择、依赖和补充验收条件，能处理否定与条件表达；服务端校验允许的任务类型、目标可用性、依赖缺失、重复与循环，再绑定当前仓库的 claim。原关键词规划仅作为明确标记的降级路径。
- **有限 replan**：先按规则补齐明确缺口，只允许追加新任务，保留已确认任务与 claim，成功任务不重跑。默认不调用模型；显式开启 `WORKFLOW_REPLAN_MODEL_ENABLED` 后，仅规则没有追加任务时尝试模型补充。默认最多一次、上限两次。
- **Observer**：先检查硬门禁、任务覆盖、证据缺口与人工确认。规则已发现问题时不再追加模型调用；否则比较已提供事实的具体矛盾，不做无来源的外部真实性审计。每个模型 finding 必须引用两个不同事实及可逐字校验的原文，不能因引用只有定位信息、可选输出为空或证据数不等于引用数就告警。
- **Observer 资源与降级**：独立等待上限默认 20 秒、输出上限 1800 tokens；官方 DeepSeek 接口使用非思考模式，其他兼容接口不发送 DeepSeek 专有参数。模型不可用记录在 `model_review`，要求人工复核，不伪装成业务冲突，也不伪装成已完成语义检查。原文引用校验不等于逻辑正确性证明，置信度也不是校准概率。
- **Synthesis**：默认以规则保留决策、完整摘要、finding 及五段报告，不额外调用模型。显式开启 `WORKFLOW_SYNTHESIS_MODEL_ENABLED` 才增加受引用和决策代码约束的模型叙述；任何模式都不能授权合并、发布或外部写入。
- **Orchestrator**：由程序按依赖调度，负责并发、超时、结果收集和重规划次数，不使用模型决定执行机制。

处理来源区分 `llm`（有效模型输出）、`rules`（按策略使用规则，非故障）和 `rules_fallback`（模型失败或不可用）。有意使用规则不会增加 `model_fallback_count`；初始规划与最后重规划的模式分别保存，避免把规则重规划误称为初始规划未用模型。

在 `backend` 目录运行离线回归：

```bash
python -m pytest app/tests/test_workflow_models.py app/tests/test_workflow_orchestrator.py -q
```

真实模型测试使用隔离的测试数据，不连接真实 GitHub 仓库、不执行外部写操作，但会产生模型费用。配置自己的 `LLM_*`，并显式设置 `DEVFLOW_RUN_LIVE_LLM=1` 后运行：

```bash
python -m pytest app/tests/test_workflow_live_models.py -v
```

这些测试覆盖自然语言规划、语义冲突、规则重规划，以及模型 Planner、真实 PR/CI 分析和规则综合的完整链路。离线 `test_workflow_policy.py` 另覆盖默认策略、引用伪造、超时取消、字段契约与故障时人工复核。它们不等于对任意自然语言或生产仓库的正确性保证。

## RAG 知识问答系统

项目内置完整的 RAG 链路：知识库创建向导、文档解析、段落感知切片、Embedding、向量/关键词混合检索、重排、召回测试、问答工作室、上下文组装、基于证据生成和编号引用。支持 TXT、Markdown、PDF、DOCX、JSON、CSV 与日志文件；上传时按 SHA-256 在同一仓库内查重。后台解析前会再次核对文件内容，发现与上传时不一致就停止处理并提示重新上传。

对话链路采用**混合 RAG**：`ContextAssembler` 会在调用 ChatAgent 前按原始问题检索并注入证据；进入推理循环后，模型仍可把 `rag.search_similar_documents` 当作工具，改写查询、连续补查不同资料，并根据多次工具结果交叉验证答案。

项目不会把所有私域数据都向量化。只有需要跨来源语义召回、会反复使用的非结构化知识进入 RAG；源码与配置以当前 checkout 为准，优先通过 `workspace.search_code` 与 `workspace.read_file` 检索；Issue、PR、CI 的状态字段、团队成员和周报等结构化或派生数据直接查数据库/API。RAG 返回的是候选证据，涉及实时状态和当前代码时仍要回到权威数据源核验。

如果更早版本仍保留旧的索引范围，请对每个知识库调用一次 `POST /api/rag/{repo_id}/reindex`。重建会按新边界清理历史向量与旧会话 Document；只部署代码不会主动删除已有索引。

知识库默认选择 `Qwen/Qwen3-Embedding-0.6B` 与 `qwen3-rerank`。安装 `backend/requirements-local-embedding.txt` 后可运行本地 Qwen Embedding；配置 `DASHSCOPE_API_KEY`、`RERANK_BASE_URL` 后可切换百炼 `text-embedding-v4` 与 `qwen3-rerank`。默认 Embedding 依赖缺失时系统会明确报错，不会在生产配置下静默改用另一套向量空间；只有演示脚本会显式选择 deterministic embedding。

RAG API：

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

## ChatAgent RAGAS 评测

项目附带 5 条固定评测题和 4 份配套知识文档（[docs/datas/](docs/datas/README.md)）。先在仓库根目录检查文件：

```powershell
python scripts/prepare_eval_data.py --check
```

后端就绪后，使用后端虚拟环境的 Python 导入知识并确认套件 `ready=true`：

```powershell
.\backend\.venv\Scripts\python.exe scripts/prepare_eval_data.py --demo-repo
```

已有仓库可以改用 `--repo-id <仓库UUID>`。也可以直接提交并等待结果（会真实调用模型与 Judge，可能产生费用）：

```powershell
.\backend\.venv\Scripts\python.exe scripts/prepare_eval_data.py --demo-repo --run --output .data/eval-demo-result.json
```

启动主应用后打开 `http://127.0.0.1:3000/evals`，选择仓库、固定评测集和 Top-K，再点击「运行固定 RAGAS 评测」。评测会在隔离会话中真实运行生产 ChatAgent 和工具集，收集预检索与 Agent 二次检索证据，然后使用 Ragas 0.4 Collections API 计算 Context Precision、Context Recall、Faithfulness、Answer Relevancy 和 Agent Goal Accuracy。结果会保存评测集 Hash、阈值、逐题工具轨迹、检索证据、硬规则与失败诊断，便于对同一基线做回归。

默认 Judge 复用 `LLM_API_KEY`、`LLM_BASE_URL` 和 `LLM_MODEL`；也可以通过 `.env` 中的 `RAGAS_JUDGE_API_KEY`、`RAGAS_JUDGE_BASE_URL`、`RAGAS_JUDGE_MODEL` 单独配置。评测基线位于 `docs/datas/evals/rag_cases.json`（套件 ID：`devflow-real-project-rag-baseline`），套件列表和加载器会检查用例引用的文档是否已进入当前仓库知识库。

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

提交接口会立即返回 `queued` 状态和 `eval_id`，ChatAgent 与 RAGAS 在后台继续运行。通过 `GET /api/evals/{eval_id}` 轮询 `result.progress`；状态变为 `passed`、`failed`、`error` 或 `no_cases` 时结束。网页会自动轮询，刷新或离开页面不会中断已经提交的任务。

整体通过要求硬规则全部满足，并且五项语义指标都达到 `.env` 中对应的 `RAGAS_*_MIN` 门槛（默认：Context Precision ≥ 0.75、Context Recall ≥ 0.80、Faithfulness ≥ 0.90、Answer Relevancy ≥ 0.80、Agent Goal Accuracy ≥ 0.80、工具调用相关指标 ≥ 0.90）。页面把「执行状态」和「质量状态」分开显示：低分是质量失败；Judge 调用失败或指标缺失是评测不完整，不能伪装成质量结论。

评测失败后可以在同一页面：

- 展开 Case 查看实际回答、参考答案、检索来源、工具轨迹和可执行诊断；
- 对 Judge 超时或缺失指标点击「仅重试异常评分」，复用已保存的回答和证据，不重新运行 ChatAgent；
- 选择两个相同评测集 Hash、Ragas/Judge 配置和 Top-K 的结果做回归对比；
- 生成 `create_issue` 类型的 ActionDraft，把失败 Case、证据和建议带入人工确认流程，不会直接写入 GitHub。

更多说明见 [固定评测集操作说明](docs/datas/README.md)。

## 仓库同步与并发控制

仓库页的手动同步默认读取 Issue、PR、CI 以及 PR 文件、Review 评论、Job 的全部分页。`POST /api/repos/{repo_id}/sync` 的 `limit` 表示每类主记录的总数上限，省略或传 `null` 为全部分页；达到上限且还有后续记录时会标记为 `partial`。首次接入默认只取少量记录；定时同步默认读取全部分页，也可通过 `AUTO_SYNC_LIMIT` 设置总数上限。所有同步均会报告实际覆盖范围。

同步状态区分：

- `completed`：所选数据源完整完成；
- `empty`：请求成功但为空；
- `partial`：数量上限或部分失败；
- `failed`：所选主接口全部失败；
- `skipped`：未选择数据源。

响应中的 `sources`、`errors` 与 `/sync-status` 可查看覆盖范围和失败原因；失败时保留已有明细，不更新最近成功同步时间。仓库健康分析会检查数据是否为空、同步是否完整及是否超过 24 小时；数据不足时明确提示，Observer 阻止据此给出可推进的结论。旧数据库缺少可验证的同步记录时需要重新同步；升级后重启后端，启动流程会自动补充 `repositories.sync_metadata` 字段并保留原有数据。

同一仓库的手动同步、定时同步和脚本同步共用互斥控制；重复触发时接口返回 `409` 和明确提示，不再排队占用数据库。PostgreSQL 使用会话级 advisory lock，支持多个后端进程；SQLite 演示环境仅提供单进程互斥，应以单后端进程运行。

同步先拉完所选主记录和明细，再在工作线程中用独立 Session、短事务统一写入。远端请求失败仍保留原有明细；发布失败整体回滚。PostgreSQL 写入阶段的锁等待上限为 5 秒，单条语句上限为 30 秒；取消请求时会先等正在执行的数据库操作完成，再释放互斥。

评测每条用例使用当前仓库关系库输入的可丢弃副本，保留来源 UUID 与知识库配置，不复制正式聊天历史或其他仓库。Agent、工具、记忆检索与运行时写入使用该副本；工作区文件和向量召回仍读取现有来源，不代表冻结了外部服务。聊天证据按会话重建，不会删除其他会话或仓库共享证据。后台评测与聊天准备阶段的阻塞操作均不在 API 事件循环上执行。

后台任务仍在后端进程内运行，**并非持久任务队列**。正常取消评测会保存中断状态；进程被强制终止时，旧评测仍可能保留 `queued/running`，需确认原进程已退出后重新提交，不能把旧状态当作任务仍在执行。

## 历史工具结果微压缩

`MessageStore.context_projection()` 从当前活动消息关联的 `ChatSession` 工具事件生成历史视图，兼容消息元数据中的旧事件和独立工具消息。`ContextAssembler` 先按压力微压缩，再分配近期历史预算；原始消息和封存记录不回写、不删除。

微压缩只处理离开近期保护区的可恢复长工具结果，保留来源、调用 ID、相关摘录和回读参数。普通助手回答不会被当作工具结果处理。正式摘要与压力估算也包含工具结果，摘要边界之前未保留的工具记录不会重新注入。

在 `backend` 目录运行 `python -m pytest app/tests/test_history_microcompact.py -q`，可验证普通与流式聊天跨轮接入、保护条件、会话隔离、摘要边界、无模型微压缩和原始记录回读。测试使用脚本模型与内存数据库，不调用付费模型。

## 测试

在 `backend` 目录执行离线测试：

```bash
python -m pytest app/tests -q
```

测试默认使用 SQLite 内存/临时库，不访问真实 GitHub、不调用付费模型。部分测试默认跳过：

- 需要专用 PostgreSQL 测试库的测试：设置 `DEVFLOW_TEST_POSTGRES_URL` 后运行（测试会创建并清理专属临时 schema）；
- 需要真实模型的测试：设置 `DEVFLOW_RUN_LIVE_LLM=1` 且配置 `LLM_API_KEY` 后运行，会产生模型费用。

运行整套测试时，不要把 `MILVUS_ENABLED`、`RAG_LLM_ENABLED`、`RAGAS_ENABLED` 全局设为 false：部分用例会断言这些开关默认开启时的行为；如果本机系统代理未绕过 localhost，可设置 `NO_PROXY=127.0.0.1,localhost,::1`。

CI（GitHub Actions）在每次 push / PR 到 `main` 时运行：

- 后端：Python 3.12，SQLite 内存库，`python -m pytest app/tests -q`；
- 前端：Node 20，`npm ci`、`npm run lint`、`npm run build`。

详见 [.github/workflows/ci.yml](.github/workflows/ci.yml)。

## 项目结构

```text
DevFlow-AI/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI 路由（repos / issues / pull-requests / workflow-runs / chat / rag / evals / ...）
│   │   ├── core/                # 配置、安全等核心模块
│   │   ├── db/                  # SQLAlchemy 模型与会话
│   │   ├── mcp/                 # MCP 集成
│   │   ├── schemas/             # Pydantic 请求与响应模型
│   │   ├── services/            # agents / evals / github / llm / rag / skills 等业务服务
│   │   ├── skills/              # 各 Skill 的 SKILL.md 与资源
│   │   └── tests/               # 后端测试（pytest）
│   ├── requirements.txt
│   └── requirements-local-embedding.txt
├── frontend/                    # Next.js 15 App Router 前端
│   ├── app/                     # 页面：对话 / 仓库 / Issue / PR / CI / 工作流 / RAG / 评测 / 报告 等
│   ├── components/
│   └── lib/
├── scripts/                     # 演示启动、种子数据、评测数据准备、同步等脚本
├── docs/                        # 架构、API、评测数据与截图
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

## 文档

- [更新日志](CHANGELOG.md)
- [系统设计](docs/architecture/system_design.md)
- [多 Agent 工作流](docs/architecture/agent_workflow.md)
- [安全说明](docs/architecture/security.md) / [安全策略](SECURITY.md)
- [数据库结构说明](docs/architecture/database_schema.md)
- [API 概览](docs/api/openapi.md)（完整 OpenAPI 见运行中的 `http://localhost:8000/docs`）
- [固定评测集与配套知识](docs/datas/README.md)

## 贡献与反馈

欢迎提交 Issue、功能建议和 Pull Request！在参与之前请阅读：

- [贡献指南](CONTRIBUTING.md)
- [行为准则](CODE_OF_CONDUCT.md)
- [安全策略](SECURITY.md)

请不要在公开 Issue 中粘贴 API Key、GitHub Token 或任何其他密钥。安全漏洞请通过 [GitHub 私密漏洞报告](https://github.com/dyzlog/DevFlow-AI/security/advisories/new) 提交。

## 安全与免责声明

- 本项目定位为**本地运行或受控环境中的研发协作辅助工具**，当前没有真实的账号登录与多租户隔离体系；**请勿将未加防护的后端直接暴露到公网**。
- AI 生成的分析、审查意见、修复建议与评测结论仅供参考，可能出错或遗漏，**不能替代人工判断、测试与代码审查**，也不应作为合并、发布或授权的唯一依据。
- AI 不会直接改动外部系统：对外写入以操作草稿形式保存，必须经人工确认后才会调用 GitHub API，建议使用权限最小化的 Token；部署前请阅读 [SECURITY.md](SECURITY.md) 并修改 `TOKEN_ENCRYPTION_KEY`、配置 `GITHUB_WEBHOOK_SECRET`。
- 项目内置演示数据与评测数据均为合成内容，不代表真实业务数据。使用真实仓库时请遵守相关协议与数据安全要求。
- 请勿在 Issue、PR、日志、截图或配置文件中提交任何密钥与个人敏感信息。

## 许可证

本项目采用 [MIT License](LICENSE) 开源，Copyright (c) 2026 dyzlog。
