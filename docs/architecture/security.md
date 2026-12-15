# Security

> 更完整的安全策略与漏洞报告方式见根目录 [SECURITY.md](../../SECURITY.md)。

## 凭据与密钥

- API Key 和 GitHub Token 只通过环境变量或用户输入提供，不要写入源码、测试或提交到仓库。
- 不在日志中打印 token 或完整密钥。
- 需要持久化的 GitHub Token 使用 Fernet 加密保存，密钥来自 `TOKEN_ENCRYPTION_KEY`；默认值 `change-me-in-local-dev` 仅用于本地开发，生产环境必须更换为随机密钥。
- 配置 `GITHUB_WEBHOOK_SECRET` 后，`/api/webhooks/github` 会校验 `X-Hub-Signature-256`；未配置时不会验签，生产环境务必设置。

## 外部操作安全边界

- AI 不会直接改动外部系统：对外写入（评论、创建 Issue 等）以 `ActionDraft` 草稿形式保存，需要人工确认后才通过 GitHub API 执行，并记录审计日志。
- 不确认、不执行外部写入；建议使用最小权限的 Token。
- 执行结果不确定时使用 `reconcile` 核对，避免重复写入。

## 权限与隔离

- 当前项目没有真实的账号登录与多租户体系，后端以演示用户角色（`owner` / `maintainer` / `developer` / `viewer`）进行权限检查。
- 仅适合在本地或受控环境中运行；不要将未加防护的后端直接暴露到公网，多人使用时应在前置认证层之后部署。
- 工作区工具只应访问配置的仓库检出目录，请避免在该目录放置与项目无关的敏感文件。
