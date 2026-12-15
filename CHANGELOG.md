# DevFlow AI 更新日志

最新记录排在最前。时间均为北京时间（UTC+8）。

## 2026-12-15 GitHub 开源发布整理

### 新增仓库文档与自动化

- 重写 [README.md](README.md) 并新增 [README.en.md](README.en.md)：补充界面截图、本地演示模式、配置说明、RAG、评测与并发同步细节。
- 新增 [LICENSE](LICENSE)（MIT）、[CONTRIBUTING.md](CONTRIBUTING.md)、[SECURITY.md](SECURITY.md)、[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)、Issue/PR 模板、Dependabot 与 GitHub Actions CI（[.github/workflows/ci.yml](.github/workflows/ci.yml)）。
- 新增界面截图：`docs/images/dashboard.png`、`docs/images/rag.png`、`docs/images/issues.png`、`docs/images/evals.png`，均来自本地 SQLite 演示环境与合成演示数据。
- 清理文档中残留的历史表述，并同步更新 [docs/architecture/security.md](docs/architecture/security.md) 以如实描述当前权限与写回边界。
- 补全 [docs/api/openapi.md](docs/api/openapi.md)（按领域列出全部 101 个端点），完善 [docs/architecture/system_design.md](docs/architecture/system_design.md) 与 [docs/architecture/database_schema.md](docs/architecture/database_schema.md)，并修正 [docs/architecture/agent_workflow.md](docs/architecture/agent_workflow.md) 中关于安全写回的过期描述。
- `scripts/start_rag.ps1` 增加 UTF-8 BOM，修复 Windows PowerShell 5.1 下中文解析失败的问题。

### 仓库清理与依赖维护

- 统一演示与评测的示例命名：演示仓库改为 `devflow-demo/devflow-sample-api`、评测演示仓库改为 `devflow-demo/devflow-eval-demo`、评测运行改为 `devflow-fixed-rag-eval`、结果文件示例改为 `.data/eval-demo-result.json` / `.data/eval-demo-partial.json`；相关文档、脚本、测试与截图同步更新。
- 删除两个未被引用的旧脚本（简历模板生成与图片归档辅助工具）。
- [.github/dependabot.yml](.github/dependabot.yml) 为 pip、npm、github-actions 统一忽略 `semver-major` 更新，并关闭了此前由首轮扫描创建的 10 个 Dependabot PR。
- 前端升级 `next` 与 `eslint-config-next` 到 `15.5.29`（保持 15.x 精确版本），并执行 `npm audit fix` 修复无需破坏性变更的依赖告警；`npm audit` 剩余 2 项（Next.js 15.x 及其内置 postcss），修复需要升级到 Next.js 16 主版本。
- 重新生成 `docs/images/` 下的四张界面截图，改用新的演示仓库命名。
- 新增项目主页 `docs/index.html`（GitHub Pages 发布），README 增加 CI、Release 徽章与项目主页入口。
- 发布首个开源版本 `v0.1.0`。

### 验证

- 后端离线回归：`351 passed, 34 skipped, 9 warnings`（跳过需要专用 PostgreSQL 测试库与真实模型的用例）。
- 前端：`npm run lint` 与 `npm run build` 均通过（仅 `react-hooks/exhaustive-deps` 警告）。
- 本地演示：`scripts/start_rag.ps1` 启动成功并完成演示数据初始化；RAG 页完成一次基于上传知识的检索问答（deterministic embedding、Milvus 关闭，向量索引状态为 degraded）。

## 2026-12-13 20:59

### 修复工具结果省略条数重复计算的问题

**背景**

后端的 `ChatAgent._runtime_tool_context()` 从新到旧挑选结果。如果中途跳过一条放不下的结果，随后一条较短的结果又刚好用完预算，旧版会把先前跳过的结果再算一次。

例如，剩余预算有 242 个 token，接下来的两条结果分别需要 250 和 242 个 token。第一条放不下，第二条刚好放得下。如果没有更早的结果，实际只省略了 1 条，模型收到的提示和运行诊断却都显示省略了 2 条。

**具体改动**

筛选结束后、插入提示前，用原始工具结果总数减去保留条数。中途跳过的结果和预算用完后没来得及检查的结果都只计一次。

**涉及文件与验证**

- [chat_agent.py](backend/app/services/agents/chat_agent.py) 统一计算省略条数，提示中的 `omitted_old_observations` 和诊断中的 `omitted_observations` 共用这个值。
- [test_chat_agent.py](backend/app/tests/test_chat_agent.py) 新增两种回归场景，分别验证预算用完时，是否还有一条更早的结果尚未检查。两个场景都检查保留内容和两处计数。
- 在 `backend` 目录运行 `python -m pytest app/tests/test_chat_agent.py -k counts_each_omission_once -q`。修复前能够复现，修复后两项测试均通过。
- 在同一目录运行 `python -m pytest app/tests -q`，离线回归通过 351 项，失败 0 项，有 9 条弃用警告。29 项需要专用 PostgreSQL 测试库，5 项需要调用真实模型，本次未启用这两类测试。

**升级影响**

本次只更正省略数量，保留哪些结果、排列顺序和预算扣减规则都不变。更新代码后重启后端即可，无需新增依赖、修改配置或迁移数据库。已有会话记录和历史诊断不会被改写。

## 2026-12-13 16:12

### 修复知识库文档被替换后仍沿用旧指纹入库的问题

**背景**

`process_knowledge_document()` 在提取正文前会从磁盘重新读取文件。上传接口已经保存了文件原始字节的 SHA-256，用于同一仓库内查重。旧版后台只检查文件有没有超过 12 MB。如果有人在任务排队期间把文件里的 `timeout=30` 改成 `timeout=60`，字节数不变，后台就可能把新内容和旧指纹一起写进知识库。

**具体改动**

后台先检查大小，再对刚读到的原始字节计算 SHA-256，与上传时保存的 `source.checksum` 比较。校验通过后直接解析这份数据，无需再次读取磁盘。校验失败时，任务标记为 `failed`，提示「文件内容与上传时不一致，请重新上传」，并在提取正文、切分和写入向量前停止。

**涉及文件与验证**

- [document_processing.py](backend/app/services/rag/document_processing.py) 在首次处理和重试共用的入口增加校验。
- [test_document_integrity.py](backend/app/tests/test_document_integrity.py) 覆盖原文件恰好达到上限、文件被等长替换、文件超出上限三个场景。三项测试均通过。
- 在 `backend` 目录运行 `python -m pytest app/tests/test_document_integrity.py -q` 可复现这三项测试。

**升级影响**

更新代码后重启后端即可，无需新增依赖、迁移数据库或重建索引。已入库的文档不会自动重新校验。后续上传或重试时，如果磁盘上的内容已经改变，直接重试仍会失败，请确认文件内容后重新上传。
