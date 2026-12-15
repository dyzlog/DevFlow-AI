# DevFlow AI 更新日志

最新记录排在最前。压缩包文件名末尾的八位数字是更新日期。当天有多次更新时，请查看记录中的北京时间。

## 2026-12-13 20:59（北京时间）

本次发布包含 `完整项目源码【DevFlow AI】_20261213.zip` 和 `完整项目源码（详细注释版）【DevFlow AI】_20261213.zip`，两个版本的执行逻辑相同。

### 修复工具结果省略条数重复计算的问题

**问题出处**

[9.3｜源码解析：上下文预算与渐进式压缩怎样运行](https://icnaxnmh86kx.feishu.cn/wiki/WJw2wYbNCifIgokGX3TchCsqndc) 介绍了每轮对话中工具结果的预算。后端的 `ChatAgent._runtime_tool_context()` 从新到旧挑选结果。如果中途跳过一条放不下的结果，随后一条较短的结果又刚好用完预算，旧版会把先前跳过的结果再算一次。

例如，剩余预算有 242 个 token，接下来的两条结果分别需要 250 和 242 个 token。第一条放不下，第二条刚好放得下。如果没有更早的结果，实际只省略了 1 条，模型收到的提示和运行诊断却都显示省略了 2 条。

**具体改动**

筛选结束后、插入提示前，用原始工具结果总数减去保留条数。中途跳过的结果和预算用完后没来得及检查的结果都只计一次。

**涉及文件与验证**

- [chat_agent.py](backend/app/services/agents/chat_agent.py) 统一计算省略条数，提示中的 `omitted_old_observations` 和诊断中的 `omitted_observations` 共用这个值。
- [test_chat_agent.py](backend/app/tests/test_chat_agent.py) 新增两种回归场景，分别验证预算用完时，是否还有一条更早的结果尚未检查。两个场景都检查保留内容和两处计数。
- 在 `backend` 目录运行 `python -m pytest app/tests/test_chat_agent.py -k counts_each_omission_once -q`。两个版本修复前均能复现，修复后两项测试均通过。两版各有 55 项对话与上下文相关测试通过。
- 在同一目录运行 `python -m pytest app/tests -q`，两版各通过 351 项，失败 0 项，有 9 条弃用警告。29 项需要专用 PostgreSQL 测试库，5 项需要调用真实模型，本次未启用这两类测试。

**对比上个版本的影响**

与 2026-12-13 16:12（北京时间）的同名源码包相比，本次只更正省略数量，保留哪些结果、排列顺序和预算扣减规则都不变。更新代码后重启后端即可，无需新增依赖、修改配置或迁移数据库。已有会话记录和历史诊断不会被改写。

## 2026-12-13 16:12（北京时间）

本次发布包含 `完整项目源码【DevFlow AI】_20261213.zip` 和 `完整项目源码（详细注释版）【DevFlow AI】_20261213.zip`，两个版本的执行逻辑相同。

### 修复知识库文档被替换后仍沿用旧指纹入库的问题

**问题出处**

[7.6｜源码解析：知识库文档怎样完成解析、切分与向量入库](https://icnaxnmh86kx.feishu.cn/wiki/GGtGw61EZiGBwFkbxLqcrVHSnzb#doxcn13883RjG9sBUtnSIFXT5xc) 中，`process_knowledge_document()` 在提取正文前会从磁盘重新读取文件。

上传接口已经保存了文件原始字节的 SHA-256，用于同一仓库内查重。旧版后台只检查文件有没有超过 12 MB。如果有人在任务排队期间把文件里的 `timeout=30` 改成 `timeout=60`，字节数不变，后台就可能把新内容和旧指纹一起写进知识库。

**具体改动**

后台先检查大小，再对刚读到的原始字节计算 SHA-256，与上传时保存的 `source.checksum` 比较。校验通过后直接解析这份数据，无需再次读取磁盘。校验失败时，任务标记为 `failed`，提示「文件内容与上传时不一致，请重新上传」，并在提取正文、切分和写入向量前停止。

**涉及文件与验证**

- [document_processing.py](backend/app/services/rag/document_processing.py) 在首次处理和重试共用的入口增加校验。
- [test_document_integrity.py](backend/app/tests/test_document_integrity.py) 覆盖原文件恰好达到上限、文件被等长替换、文件超出上限三个场景。三项测试均通过。
- [README.md](README.md) 增加本日志的入口，并更新文档上传说明。详细注释版同时调整了部分注释的措辞。

在 `backend` 目录运行 `python -m pytest app/tests/test_document_integrity.py -q` 可复现这三项测试。

**对比上个版本的影响**

与 `20261210` 版相比，更新代码后重启后端即可，无需新增依赖、迁移数据库或重建索引。已入库的文档不会自动重新校验。后续上传或重试时，如果磁盘上的内容已经改变，直接重试仍会失败，请确认文件内容后重新上传。
