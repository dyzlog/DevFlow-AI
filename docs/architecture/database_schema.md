# Database Schema

DevFlow AI 使用 SQLAlchemy 2 ORM，当前共 32 张表。模型定义位于 `backend/app/db/models.py`，开发/演示环境默认启动时建表（`Base.metadata.create_all`），生产环境建议使用 Alembic 迁移。PostgreSQL 与 SQLite 均可运行。

## 表分组

### 身份与工作区

| 表 | 主要内容 |
|---|---|
| `users` | 演示用户：`name`、`role`、`github_token_encrypted` |
| `workspaces` | 工作区：`name`、`description`、`repo_ids`、`created_by` |

### 仓库、Issue、PR 与 CI 同步

| 表 | 主要内容 |
|---|---|
| `repositories` | 仓库连接信息：`owner`、`name`、`full_name`、`provider`、`api_base_url`、`clone_url`、`local_path`、`checkout_mode`、`github_token_encrypted`、`description`、`default_branch`、`last_sync_at`、`sync_metadata` |
| `issues` | GitHub Issue：`number`、`title`、`body`、`state`、`labels`、`author`、`assignees`、`closed_at` |
| `pull_requests` | GitHub PR：`number`、`title`、`body`、`state`、`author`、`base_branch`、`head_branch`、`merged_at` |
| `pr_files` | PR 变更文件：`filename`、`status`、`additions`、`deletions`、`patch` |
| `pr_review_comments` | PR Review 评论：`body`、`path`、`line`、`author` |
| `workflow_runs` | GitHub Actions 运行：`name`、`status`、`conclusion`、`html_url`、`jobs`、`logs_text` |

### 分析结果与 Agent 运行

| 表 | 主要内容 |
|---|---|
| `analysis_results` | 各类分析结果：`target_type`、`target_id`、`analysis_type`、`input_snapshot`、`result_json`、`model_name` |
| `agent_runs` | ChatAgent 运行：`conversation_id`、`user_message`、`route`、`tool_calls`、`final_answer`、`status` |
| `agent_workflow_runs` | 多 Agent 工作流运行：`goal`、`spec_json`、`observation_json`、`final_answer`、`metrics`、`status` |
| `agent_task_runs` | 工作流内任务：`workflow_id`、`task_id`、`agent_name`、`task_type`、`claim_json`、`input_json`、`result_json`、`status` |
| `eval_runs` | 评测运行：`name`、`result_json`（指标与 Markdown 报告） |

### 对话、记忆与反馈

| 表 | 主要内容 |
|---|---|
| `conversations` | 会话：`repo_id`、`title`、`status`、`message_count` |
| `chat_messages` | 消息记录：`conversation_id`、`role`、`content`、`route`、`tool_calls`、`metadata` |
| `chat_sessions` | 封存的会话上下文：`transcript_json`、`digest`、`status`、`sealed_at` |
| `conversation_memories` | 会话级记忆：`summary`、`facts`、`decisions`、`open_questions`、`tasks`、`user_preferences`、`citations` |
| `thread_memories` | 仓库/线程级记忆（字段同上） |
| `memory_candidates` | 待审核记忆候选：`session_id`、`kind`、`title`、`content`、`status`、`source` |
| `recall_events` | 记忆召回事件：`tool_name`、`query`、`scope`、`mode`、`status`、`result_count`、`results_json`、`citations_json` |
| `evidence_items` | 对话引用的证据条目：`source_type`、`source_id`、`title`、`content`、`metadata` |
| `chat_feedback` | 回答反馈：`rating`、`reason`、`comment`、`review_status`、`notification_status` |

### RAG 知识库

| 表 | 主要内容 |
|---|---|
| `documents` | 文档/证据内容：`source_type`、`source_id`、`title`、`content`、`metadata` |
| `knowledge_base_configs` | 仓库 RAG 配置：Embedding 提供方/模型/维度、`retrieval_method`、重排、`top_k`、阈值、`chunk_size`/`chunk_overlap` |
| `knowledge_source_documents` | 上传知识文档：`name`、`source_type`、`status`、`stored_path`、`content_type`、`checksum`、`file_size`、`character_count`、`chunk_count`、`error_message` |
| `retrieval_test_runs` | 召回测试：`query`、`retrieval_config`、`results_json`、`duration_ms` |
| `knowledge_graph_edges` | 知识图谱边：`from_type`、`from_id`、`to_type`、`to_id`、`relation`、`confidence`、`source` |

### 代码图与项目索引

| 表 | 主要内容 |
|---|---|
| `project_index_states` | 项目知识索引状态：`status`、`fingerprint`、`last_scan_at`、`snoozed_until`、`docs_indexed`、`docs_total`、`summary_json` |
| `code_symbols` | 代码符号：`path`、`name`、`kind`、`language`、`start_line`、`end_line`、`branch`、`commit_sha`、`pr_id`、`pr_number` |
| `code_relations` | 代码关系：`source_symbol_id`、`target_symbol_id`、`relation_type`、`path`、`branch`、`pr_id`、`pr_number` |

### 安全草稿与审计

| 表 | 主要内容 |
|---|---|
| `action_drafts` | 待确认的外部写操作：`draft_type`、`target_type`、`target_id`、`title`、`content`、`risk_level`、`status`、`created_by`、`confirmed_by`、`executed_at`、`execution_result`、`error_message` |
| `audit_logs` | 审计日志：`user_id`、`repo_id`、`action`、`target_type`、`target_id`、`status`、`request_json`、`result_json` |

## 关系约定

- 业务表通过 `repo_id` 归属到 `repositories.id`；Issue/PR/CI 与分析结果通过 `target_type` + `target_id` 多态关联。
- JSON 列（`*_json`、`metadata`、`labels` 等）在 PostgreSQL 中使用 JSON/JSONB，在 SQLite 中按文本序列化，由 ORM 统一读写。
- `workflow_runs.jobs` 保存 GitHub Actions jobs 和 steps，用于定位失败 job；`documents.metadata` 保存标签、文件路径、状态和时间范围，用于 RAG 过滤。
