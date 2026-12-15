# System Design

DevFlow AI 是一个由 Next.js 前端、FastAPI 后端、PostgreSQL/pgvector 数据层、Milvus 向量检索和自定义多 Agent 工作流组成的研发协作平台：它把仓库里的 Issue、PR、CI、知识库和本地代码组织成可引用、可复核的上下文，让 ChatAgent 与专项 Agent 给出结构化建议，并把所有对外写操作收敛为需人工确认的安全草稿。

## 总体结构

```mermaid
flowchart TD
  User --> Frontend[Next.js 15 前端]
  Frontend -->|REST / SSE| Backend[FastAPI 后端]
  Backend --> GitHub[GitHub API / Webhook]
  Backend --> PG[(PostgreSQL + pgvector)] 
  Backend --> Milvus[(Milvus 向量库)]
  Backend --> LLM[LLM / Embedding / Rerank]
  Backend --> Agents[ChatAgent · 专项 Agent · WorkflowOrchestrator]
  Agents --> Backend
  Agents --> Workspace[本地仓库检出目录]
  Backend --> SQLite[(SQLite 本地演示库)]
```

## 分层职责

| 层 | 说明 |
|---|---|
| 前端 `frontend/` | App Router 页面（Dashboard、Issue、PR、CI、RAG 工作室、评测、草稿、工作区、报告、Code Graph、项目知识等），`lib/` 封装 API 与流式响应 |
| API 层 `backend/app/api/routes/` | 18 个路由模块，按仓库、Issue、PR、CI、Chat、RAG、评测、草稿、报告、Skill、Webhook 等划分 |
| 服务层 `backend/app/services/` | `github`（API 客户端、同步、写回）、`agents`（Chat/Issue/PR/CI/Observer/Safety/Synthesis/Planner 等）、`rag`（解析、切片、Embedding、检索、重排、上下文组装）、`evals`、`llm`、`skills` |
| 存储层 `backend/app/db/` | SQLAlchemy 2 模型与会话管理；`core/config.py` 通过环境变量加载配置；`core/security.py` 处理加密等安全能力 |
| MCP / Skill | `backend/app/mcp/` 与 `backend/app/skills/*/SKILL.md`：按需加载的领域技能与外部工具接入 |

## 关键请求流

1. **仓库同步**：`POST /api/repos/{repo_id}/sync` → GitHub 客户端拉取仓库元数据、Issue、PR、PR 文件、Review 评论、Workflow runs 与失败 Job 日志 → 写入关系库并在同仓库内互斥（PostgreSQL advisory lock 多进程 / SQLite 单进程），同步状态写入 `sync_metadata`。
2. **对话与工具调用**：`POST /api/chat` → `ChatAgent` 使用 LLM 原生工具调用（也可用 `/api/chat/stream` 走 SSE）→ 工具可访问仓库结构化数据、RAG 检索、工作区代码（list/read/search）、记忆与 Skill；上下文由 `ContextAssembler` 先做历史微压缩、RAG 预检索和预算分配后组装。
3. **多 Agent 工作流**：`workflow.run_engineering_review` → `PlannerAgent` 产出受白名单约束的 `WorkflowSpec` → `WorkflowOrchestrator` 按依赖并行调度专项 Agent → `ObserverAgent` 规则优先、必要时做有限语义复核 → 规则优先的 `SynthesisAgent` 汇总结论，全部运行记录持久化到 `agent_workflow_runs` / `agent_task_runs`。
4. **RAG 知识问答**：上传/连接文档 → 解析为切片 → Embedding 写入 Milvus（或本地演示的降级模式）→ `/api/rag/{repo_id}/search` 与 `/ask` 返回带引用的证据；ChatAgent 推理时也可通过 `rag.search_similar_documents` 二次召回。
5. **安全写回**：Agent 只创建 `ActionDraft` → 用户通过 `/api/action-drafts/{draft_id}/confirm` 显式确认 → 后端调用 GitHub API 执行并记录 `audit_logs`；状态不确定时用 `reconcile` 核对，避免重复写入。
6. **评测**：`POST /api/evals/rag/run` 异步执行固定评测集（RAGAS 指标 + 阈值判定）→ 结果可通过 `/api/evals/{eval_id}` 轮询，失败题可 `rescore`、对比，或生成 Issue 草稿。

## 数据与运行模式

| 存储 | 用途 |
|---|---|
| PostgreSQL + pgvector | 默认生产/开发数据库（`DATABASE_URL`）；同时提供 pgvector 扩展能力 |
| SQLite | 本地开发与演示（`scripts/start_rag.ps1` 默认 `.data/devflow-local-demo.db`） |
| Milvus | 默认向量检索后端（`MILVUS_ENABLED=true`）；本地演示关闭时为 `degraded`，改用关键词/降级检索 |
| 本地文件系统 | 仓库检出目录（`REPO_CHECKOUT_DIR`）、上传文件（`UPLOAD_DIR`）、PR 快照与工作区 |

Docker Compose 提供 `postgres`（pgvector 镜像）、`etcd`、`minio`、`milvus` 及可选 `redis`；本地演示模式不依赖这些容器。

## 非目标与边界

- 当前没有真实账号登录与多租户隔离，仅适合本地或受控环境运行（见 [security.md](security.md)）。
- 多 Agent 工作流是受约束的中心化流程，不是无限自治系统；模型输出始终经过程序校验，且不能越权授权外部写入。
- 模型不可用、超时或输出非法时显式降级为 `rules` / `rules_fallback` 并在结果中说明，不隐藏失败。
