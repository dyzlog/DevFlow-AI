# 贡献指南

感谢你对 DevFlow AI 的关注！无论是修复缺陷、改进文档、补充测试还是提出新想法，都欢迎参与。参与本项目即表示你同意遵守 [行为准则](CODE_OF_CONDUCT.md)。

## 目录

- [反馈问题与建议](#反馈问题与建议)
- [本地开发环境](#本地开发环境)
- [代码与文档规范](#代码与文档规范)
- [测试要求](#测试要求)
- [提交 Pull Request](#提交-pull-request)
- [安全相关](#安全相关)

## 反馈问题与建议

- 提交前请先搜索已有 Issue，避免重复。
- **报告缺陷**：使用 [Bug 报告模板](https://github.com/dyzlog/DevFlow-AI/issues/new?template=bug_report.yml)，写清复现步骤、期望结果、实际结果与运行环境；日志中请移除密钥、Token 等敏感信息。
- **提出功能建议**：使用 [功能建议模板](https://github.com/dyzlog/DevFlow-AI/issues/new?template=feature_request.yml)，重点说明要解决的场景和问题。
- **安全漏洞**：请勿在公开 Issue 中披露，按照 [SECURITY.md](SECURITY.md) 私下报告。
- **使用问题**：欢迎在 [Discussions](https://github.com/dyzlog/DevFlow-AI/discussions) 中提问与交流。

## 本地开发环境

- Python 3.11+（CI 使用 3.12）
- Node.js 20+
- Docker（可选，用于 PostgreSQL + pgvector、Milvus 等依赖）

完整的启动步骤、依赖安装与配置项见 [README.md](README.md) 的「快速开始」与「配置说明」。

开发时建议：

- 不要提交 `.env`、真实密钥、Token、数据库文件、日志和本地数据目录；[.gitignore](.gitignore) 已忽略常见文件。
- 离线运行测试时，可复用以下环境变量（与 CI 一致）：

  ```powershell
  $env:DATABASE_URL="sqlite+pysqlite:///:memory:"
  $env:MILVUS_ENABLED="false"
  $env:EMBEDDING_PROVIDER="deterministic"
  $env:EMBEDDING_MODEL="deterministic-demo"
  $env:EMBEDDING_DIMENSIONS="128"
  $env:AUTO_SYNC_ENABLED="false"
  $env:RAG_LLM_ENABLED="false"
  $env:RAGAS_ENABLED="false"
  $env:DEMO_MODE="true"
  $env:LLM_API_KEY=""
  ```

- 需要 PostgreSQL 的测试默认跳过，设置 `DEVFLOW_TEST_POSTGRES_URL` 后可运行。
- 需要真实模型的测试默认跳过，仅在设置 `DEVFLOW_RUN_LIVE_LLM=1` 且配置 `LLM_API_KEY` 时运行，会产生费用，请谨慎使用。

## 代码与文档规范

### 后端（Python / FastAPI）

- 遵循 PEP 8，保持类型注解完整；请求与响应模型放在 `backend/app/schemas/`。
- 路由保持“薄”，业务逻辑放在 `backend/app/services/`，便于测试与复用。
- 外部调用（GitHub、LLM、Embedding、Milvus）需要合理的超时、错误处理与降级路径，不要在日志中输出密钥或完整 Token。
- 涉及外部写入（GitHub 评论、Issue 等）的能力应默认生成草稿，并明确确认与权限边界。
- 不要通过静默切换模型或向量空间来掩盖配置错误——缺依赖或配置错误应给出清晰报错。

### 前端（TypeScript / Next.js）

- 遵循 TypeScript 严格模式，优先复用 `frontend/components` 与 `frontend/lib` 中已有组件与工具。
- 文案与交互保持中文友好，新增页面需考虑空状态、加载状态与错误状态。

### 文档

- 用户可见的能力、配置项、API 或使用方式变化时，请同步更新 `README.md`、`README.en.md`（若适用）与 `CHANGELOG.md`。
- 文档中的示例不要包含真实密钥或个人敏感信息。

## 测试要求

提交前请在本地运行：

```bash
# 后端测试（在 backend 目录下）
python -m pytest app/tests -q

# 前端检查（在 frontend 目录下）
npm run lint
npm run build
```

- 新增或修复业务逻辑时请补充对应测试；缺陷修复尽量先写出能复现问题的测试。
- 涉及模型、多 Agent 工作流、RAG 或评测的改动，请说明模型不可用或评测失败时的降级行为，并在 PR 中注明显式开启的开关。
- 前端交互改动建议在 PR 中附上截图或录屏。

## 提交 Pull Request

1. Fork 本仓库，从 `main` 创建分支，例如 `feat/issue-triage`、`fix/sync-lock`、`docs/readme`。
2. 提交信息建议遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)：`feat:`、`fix:`、`docs:`、`refactor:`、`test:`、`chore:`。
3. 保持 PR 聚焦，一个 PR 只解决一个问题；较大改动建议先开 Issue 讨论设计。
4. 按 [PR 模板](.github/pull_request_template.md) 填写变更说明、验证方式与检查清单。
5. 确保 CI（后端测试、前端 lint 与构建）通过，并及时回应 Review 意见。

## 安全相关

- 不要在 Issue、PR、日志或截图中暴露 API Key、GitHub Token、数据库密码、Webhook Secret 等敏感信息。
- 报告安全漏洞请遵循 [SECURITY.md](SECURITY.md)。感谢你帮助项目保持安全。
