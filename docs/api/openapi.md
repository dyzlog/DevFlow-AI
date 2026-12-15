# DevFlow AI API 概览

启动后端后访问 `http://localhost:8000/docs` 查看交互式 OpenAPI（Swagger UI），
`/openapi.json` 可获取完整机器可读定义，`/redoc` 为 ReDoc 视图。

当前应用共暴露 **101 个端点（含 `/health`，不含 FastAPI 自带的 `/docs`、`/redoc`、`/openapi.json`）**，
按领域分组如下。本文件是人工维护的索引，字段定义以 `/openapi.json` 为准。

## Chat 会话

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/chat` | ChatAgent 对话入口 |
| POST | `/api/chat/stream` | SSE 流式对话 |
| POST | `/api/chat/plan` | 生成执行计划 |
| POST | `/api/chat/plan/execute/stream` | 流式执行计划 |
| GET | `/api/chat/history` | 对话历史 |
| POST | `/api/chat/recommendations` | 推荐下一步问题/操作 |
| GET | `/api/chat/workflow-runs` | 对话触发的多 Agent 工作流记录 |
| GET | `/api/chat/feedback` | 反馈列表 |
| POST | `/api/chat/feedback` | 提交反馈 |
| GET | `/api/chat/feedback/metrics` | 反馈统计 |
| GET | `/api/chat/feedback/trace/{run_id}` | 反馈关联的 trace |
| PATCH | `/api/chat/feedback/{feedback_id}` | 更新反馈处理状态 |

## 仓库与同步

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/repos` | 已连接仓库列表 |
| POST | `/api/repos/connect` | 连接 GitHub/本地仓库 |
| DELETE | `/api/repos/{repo_id}` | 删除仓库 |
| POST | `/api/repos/{repo_id}/select` | 设为当前仓库 |
| POST | `/api/repos/{repo_id}/sync` | 触发同步（同仓库并发返回 409） |
| GET | `/api/repos/{repo_id}/sync-status` | 同步状态 |
| GET | `/api/repos/{repo_id}/conversations` | 仓库会话列表 |
| POST | `/api/repos/{repo_id}/conversations` | 新建会话 |
| DELETE | `/api/repos/{repo_id}/conversations/{conversation_id}` | 删除会话 |
| GET | `/api/repos/{repo_id}/team-members` | 团队成员 |
| POST | `/api/repos/{repo_id}/team-members` | 添加团队成员 |
| DELETE | `/api/repos/{repo_id}/team-members/{member_id}` | 移除团队成员 |

## Issue / PR / CI

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/repos/{repo_id}/issues` | 仓库 Issue 列表 |
| GET | `/api/issues/{issue_id}` | Issue 详情 |
| POST | `/api/issues/{issue_id}/analyze` | Issue 分析 |
| POST | `/api/issues/{issue_id}/analyze/stream` | 流式 Issue 分析 |
| GET | `/api/issues/{issue_id}/similar` | 相似 Issue |
| GET | `/api/repos/{repo_id}/pull-requests` | PR 列表 |
| GET | `/api/pull-requests/{pr_id}` | PR 详情 |
| POST | `/api/pull-requests/{pr_id}/analyze` | PR 审查 |
| POST | `/api/pull-requests/{pr_id}/analyze/stream` | 流式 PR 审查 |
| POST | `/api/pull-requests/{pr_id}/review-checklist` | Review Checklist |
| POST | `/api/pull-requests/{pr_id}/snapshot` | 生成 PR 快照 |
| POST | `/api/pull-requests/{pr_id}/worktree` | 检出 PR 工作区 |
| POST | `/api/repos/{repo_id}/pr-snapshots/cleanup` | 清理 PR 快照 |
| GET | `/api/repos/{repo_id}/workflow-runs` | CI 运行列表 |
| GET | `/api/workflow-runs/{run_id}` | CI 运行详情 |
| GET | `/api/workflow-runs/{run_id}/failed-jobs` | 失败 Job |
| POST | `/api/workflow-runs/{run_id}/analyze` | CI 失败分析 |
| POST | `/api/workflow-runs/{run_id}/analyze/stream` | 流式 CI 分析 |

## 报告、搜索与工作区

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/reports/weekly` | 工程周报 |
| POST | `/api/reports/repo-health` | 仓库健康分析 |
| POST | `/api/search` | 统一检索 |
| GET | `/api/workspaces` | 工作区列表 |
| POST | `/api/workspaces` | 创建工作区 |
| POST | `/api/workspaces/multi-repo-report` | 多仓库报告 |

## RAG 知识问答

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/rag/models` | 可用 Embedding / Rerank 模型 |
| GET | `/api/rag/repositories` | 各仓库 RAG 配置 |
| GET | `/api/rag/repositories/{repo_id}` | 仓库 RAG 详情 |
| PATCH | `/api/rag/repositories/{repo_id}/config` | 更新检索/分片/阈值配置 |
| GET | `/api/rag/repositories/{repo_id}/documents` | 知识文档列表 |
| POST | `/api/rag/repositories/{repo_id}/documents` | 上传知识文档 |
| DELETE | `/api/rag/repositories/{repo_id}/documents/{document_id}` | 删除文档 |
| GET | `/api/rag/repositories/{repo_id}/documents/{document_id}/chunks` | 文档切片 |
| POST | `/api/rag/repositories/{repo_id}/documents/{document_id}/retry` | 重试解析 |
| GET | `/api/rag/repositories/{repo_id}/retrieval-tests` | 召回测试记录 |
| POST | `/api/rag/repositories/{repo_id}/retrieval-tests` | 运行召回测试 |
| GET | `/api/rag/{repo_id}/status` | 索引/向量状态 |
| POST | `/api/rag/{repo_id}/search` | 原始检索结果 |
| POST | `/api/rag/{repo_id}/ask` | 带引用的知识问答 |
| POST | `/api/rag/{repo_id}/reindex` | 重建向量索引 |

## 仓库知识、记忆与代码图

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/repos/{repo_id}/knowledge` | 项目知识来源 |
| GET | `/api/repos/{repo_id}/knowledge/graph` | 知识图谱 |
| POST | `/api/repos/{repo_id}/knowledge/graph/rebuild` | 重建知识图谱 |
| POST | `/api/repos/{repo_id}/knowledge/notes` | 写入知识笔记 |
| POST | `/api/repos/{repo_id}/knowledge/upload` | 上传项目知识 |
| DELETE | `/api/repos/{repo_id}/knowledge/{source_id}` | 删除知识来源 |
| GET | `/api/repos/{repo_id}/memory-index/state` | 记忆索引状态 |
| POST | `/api/repos/{repo_id}/memory-index/scan` | 扫描记忆索引 |
| POST | `/api/repos/{repo_id}/memory-index/snooze` | 暂缓记忆索引 |
| GET | `/api/repos/{repo_id}/memory/candidates` | 记忆候选列表 |
| POST | `/api/repos/{repo_id}/memory/candidates/{candidate_id}/approve` | 批准记忆候选 |
| POST | `/api/repos/{repo_id}/memory/candidates/{candidate_id}/reject` | 拒绝记忆候选 |
| GET | `/api/repos/{repo_id}/memory/recall-events` | 召回事件 |
| GET | `/api/repos/{repo_id}/memory/search` | 记忆检索 |
| GET | `/api/repos/{repo_id}/memory/status` | 记忆状态 |
| POST | `/api/repos/{repo_id}/code-graph/rebuild` | 重建代码图 |
| GET | `/api/repos/{repo_id}/code-graph/search` | 代码图检索 |
| GET | `/api/repos/{repo_id}/code-symbols` | 代码符号 |

## 评测、Skill、安全草稿与 Webhook

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/evals` | 评测运行列表 |
| GET | `/api/evals/compare` | 评测对比 |
| GET | `/api/evals/suites` | 可用评测集 |
| POST | `/api/evals/run` | 基础评测 |
| POST | `/api/evals/rag/run` | 运行 ChatAgent RAGAS 评测 |
| GET | `/api/evals/{eval_id}` | 评测结果/进度 |
| POST | `/api/evals/{eval_id}/rescore` | 重评（rescore） |
| POST | `/api/evals/{eval_id}/issue-draft` | 由失败评测生成 Issue 草稿 |
| GET | `/api/skills` | Skill 列表 |
| GET | `/api/skills/mcp-status` | MCP 状态 |
| GET | `/api/skills/{skill_name}` | Skill 详情 |
| GET | `/api/action-drafts` | 安全草稿列表 |
| POST | `/api/action-drafts` | 创建草稿 |
| GET | `/api/action-drafts/{draft_id}` | 草稿详情 |
| POST | `/api/action-drafts/{draft_id}/confirm` | 人工确认后执行写回 |
| POST | `/api/action-drafts/{draft_id}/cancel` | 取消草稿 |
| POST | `/api/action-drafts/{draft_id}/reconcile` | 核对执行结果 |
| GET | `/api/action-drafts/audit-logs` | 审计日志 |
| POST | `/api/webhooks/github` | GitHub Webhook |
| GET | `/health` | 健康检查 |
