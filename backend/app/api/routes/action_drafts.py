from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
from functools import partial
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decrypt_token
from app.db.models import ActionDraft, AuditLog, Issue, PullRequest, Repository, User
from app.db.session import get_db
from app.schemas.action_drafts import ActionDraftConfirmResponse, ActionDraftCreateRequest, ActionDraftResponse, AuditLogResponse
from app.services.github.client import GitHubClient
from app.services.permissions import require_permission, write_audit_log

router = APIRouter()
COMMENT_TYPES = {"issue_comment", "pr_comment", "comment"}
GITHUB_REJECTIONS = {400, 401, 403, 404, 405, 410, 422, 429}
EXECUTION_REVIEW_DELAY = timedelta(minutes=5)
UNKNOWN_MESSAGE = "GitHub 发布结果待核对，请查看目标页面，避免重复发布。"


def _target_number(db: Session, draft: ActionDraft) -> int | None:
    meta = draft.meta or {}
    raw = meta.get("target_number") or meta.get("issue_number") or meta.get("pr_number")
    if raw is not None:
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None
    if draft.target_id and draft.target_type == "issue":
        issue = db.get(Issue, draft.target_id)
        return issue.number if issue else None
    if draft.target_id and draft.target_type in {"pull_request", "pr"}:
        pr = db.get(PullRequest, draft.target_id)
        return pr.number if pr else None
    return None


def _github_client(repo: Repository) -> GitHubClient:
    token = decrypt_token(repo.github_token_encrypted, settings.token_encryption_key) if repo.github_token_encrypted else None
    return GitHubClient(token=token, base_url=repo.api_base_url)


def _comment_marker(draft_id: UUID) -> str:
    return f"<!-- devflow-draft:{draft_id} -->"


async def _record_report() -> dict:
    return {"status": "recorded", "message": "报告草稿已在 DevFlow AI 中标记为已发送，未接入外部消息渠道。"}


def _prepare_github_draft(
    draft: ActionDraft,
    client: GitHubClient,
    owner: str,
    repo_name: str,
    issue_number: int | None,
) -> Callable[[], Awaitable[dict]]:
    draft_type = draft.draft_type.lower()
    if draft_type in COMMENT_TYPES:
        if issue_number is None:
            raise RuntimeError("评论草稿缺少 issue/pr number")
        if not draft.content.strip():
            raise RuntimeError("评论内容不能为空")
        body = f"{draft.content}\n\n{_comment_marker(draft.id)}"
        return partial(client.create_issue_comment, owner, repo_name, issue_number, body)
    if draft_type == "create_issue":
        title = draft.title or (draft.content.splitlines()[0][:120] if draft.content else "DevFlow AI Issue")
        return partial(client.create_issue, owner, repo_name, title, draft.content)
    if draft_type == "close_issue":
        if issue_number is None:
            raise RuntimeError("关闭 Issue 草稿缺少 issue number")
        return partial(client.close_issue, owner, repo_name, issue_number)
    if draft_type in {"label", "add_label", "add_labels"}:
        if issue_number is None:
            raise RuntimeError("Label 草稿缺少 issue/pr number")
        labels = draft.meta.get("labels") if draft.meta else None
        if not isinstance(labels, list) or not labels:
            labels = [draft.title] if draft.title else []
        if not labels:
            raise RuntimeError("Label 草稿缺少 labels")
        return partial(client.add_issue_labels, owner, repo_name, issue_number, [str(item) for item in labels])
    if draft_type == "send_report":
        return _record_report
    raise RuntimeError(f"暂不支持执行草稿类型：{draft.draft_type}")


def _update_draft(db: Session, draft_id: UUID, from_statuses: tuple[str, ...], **values) -> bool:
    statement = (
        update(ActionDraft)
        .where(ActionDraft.id == draft_id, ActionDraft.status.in_(from_statuses))
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    return db.execute(statement).rowcount == 1


def _get_draft(db: Session, draft_id: UUID) -> ActionDraft:
    draft = db.get(ActionDraft, draft_id, populate_existing=True)
    if draft is None:
        raise HTTPException(status_code=404, detail="未找到安全草稿")
    return draft


def _record_outcome(
    db: Session,
    draft_id: UUID,
    user: User,
    status: str,
    *,
    operation: str = "confirm",
    from_statuses: tuple[str, ...] = ("executing", "execution_unknown"),
    result: dict | None = None,
    error: str | None = None,
) -> dict:
    updated = _update_draft(
        db, draft_id, from_statuses, status=status, execution_result=result, error_message=error,
        executed_at=None if status == "execution_unknown" else datetime.now(timezone.utc),
    )
    draft = _get_draft(db, draft_id)
    if not updated:
        return {"draft": draft, "audit_id": None}
    audit = write_audit_log(
        db,
        user=user,
        repo_id=draft.repo_id,
        action=f"action_draft.{operation}.{draft.draft_type}",
        target_type=draft.target_type,
        target_id=str(draft.target_id or draft.id),
        status="success" if status == "executed" else status,
        request_json={"draft_id": str(draft.id), "draft_type": draft.draft_type},
        result_json=result if result is not None else {"error": error},
    )
    audit_id = audit.id
    db.commit()
    db.refresh(draft)
    return {"draft": draft, "audit_id": audit_id}


@router.post("", response_model=ActionDraftResponse)
async def create_action_draft(
    payload: ActionDraftCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("draft:create")),
) -> ActionDraft:
    repo = db.get(Repository, payload.repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="未找到仓库")
    draft = ActionDraft(
        repo_id=payload.repo_id,
        draft_type=payload.draft_type,
        target_type=payload.target_type,
        target_id=payload.target_id,
        title=payload.title,
        content=payload.content,
        risk_level=payload.risk_level,
        created_by=user.id,
        meta=payload.metadata,
    )
    db.add(draft)
    write_audit_log(
        db,
        user=user,
        repo_id=payload.repo_id,
        action="action_draft.create",
        target_type=payload.target_type,
        target_id=str(payload.target_id) if payload.target_id else None,
        request_json=payload.model_dump(mode="json"),
    )
    db.commit()
    db.refresh(draft)
    return draft


@router.get("", response_model=list[ActionDraftResponse])
async def list_action_drafts(
    repo_id: UUID | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_permission("repo:read")),
) -> list[ActionDraft]:
    query = db.query(ActionDraft)
    if repo_id:
        query = query.filter(ActionDraft.repo_id == repo_id)
    if status:
        query = query.filter(ActionDraft.status == status)
    return query.order_by(ActionDraft.created_at.desc()).limit(100).all()


@router.get("/audit-logs", response_model=list[AuditLogResponse])
async def list_audit_logs(
    repo_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_permission("settings:manage")),
) -> list[AuditLog]:
    query = db.query(AuditLog)
    if repo_id:
        query = query.filter(AuditLog.repo_id == repo_id)
    return query.order_by(AuditLog.created_at.desc()).limit(100).all()


@router.get("/{draft_id}", response_model=ActionDraftResponse)
async def get_action_draft(
    draft_id: UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permission("repo:read")),
) -> ActionDraft:
    draft = db.get(ActionDraft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="未找到安全草稿")
    return draft


@router.post("/{draft_id}/cancel", response_model=ActionDraftResponse)
async def cancel_action_draft(
    draft_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("draft:create")),
) -> ActionDraft:
    cancelled = _update_draft(db, draft_id, ("pending_confirmation",), status="cancelled")
    draft = _get_draft(db, draft_id)
    if not cancelled:
        db.rollback()
        raise HTTPException(status_code=400, detail="只有待确认草稿可以取消")
    write_audit_log(db, user=user, repo_id=draft.repo_id, action="action_draft.cancel", target_type=draft.target_type, target_id=str(draft.id))
    db.commit()
    db.refresh(draft)
    return draft


@router.post("/{draft_id}/confirm", response_model=ActionDraftConfirmResponse)
async def confirm_action_draft(
    draft_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("draft:approve")),
) -> dict:
    draft = _get_draft(db, draft_id)
    if draft.status != "pending_confirmation":
        raise HTTPException(status_code=400, detail="只有待确认草稿可以执行")
    repo = db.get(Repository, draft.repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="未找到仓库")

    owner, repo_name = repo.owner, repo.name
    is_comment = draft.draft_type.lower() in COMMENT_TYPES
    meta = dict(draft.meta or {})
    meta.pop("execution_comment_target", None)
    meta["execution_started_at"] = datetime.now(timezone.utc).isoformat()
    command = None
    preparation_error = None
    try:
        client = _github_client(repo)
        issue_number = _target_number(db, draft)
        command = _prepare_github_draft(draft, client, owner, repo_name, issue_number)
    except Exception as exc:
        preparation_error = str(exc)

    claimed = _update_draft(
        db, draft_id, ("pending_confirmation",),
        status="executing", confirmed_by=user.id, meta=meta,
    )
    if not claimed:
        db.rollback()
        raise HTTPException(status_code=400, detail="只有待确认草稿可以执行")
    write_audit_log(
        db,
        user=user,
        repo_id=draft.repo_id,
        action=f"action_draft.confirm.{draft.draft_type}",
        target_type=draft.target_type,
        target_id=str(draft.target_id or draft_id),
        status="executing",
        request_json={"draft_id": str(draft_id), "draft_type": draft.draft_type},
    )
    # The claim survives a lost GitHub response or a crash after publication.
    db.commit()
    if command is None:
        return _record_outcome(db, draft_id, user, "failed", error=preparation_error)

    if is_comment:
        try:
            author_id = (await client.get("/user"))["id"]
            if type(author_id) is not int or author_id < 1:
                raise ValueError("GitHub did not return a valid account ID")
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return _record_outcome(db, draft_id, user, "failed", error="无法确认 GitHub 发布账号，评论尚未发送。")
        # Persist the original destination and actor before sending the comment.
        meta["execution_comment_target"] = {
            "base_url": client.base_url, "owner": owner, "repo": repo_name,
            "number": issue_number, "author_id": author_id,
        }
        ready = _update_draft(db, draft_id, ("executing",), meta=meta)
        db.commit()
        if not ready:
            return {"draft": _get_draft(db, draft_id), "audit_id": None}

    try:
        result = await command()
        if not isinstance(result, dict) or (is_comment and not result.get("id")):
            raise ValueError("GitHub returned an incomplete execution result")
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code in GITHUB_REJECTIONS:
            return _record_outcome(db, draft_id, user, "failed", error=f"GitHub 拒绝执行（HTTP {code}）。")
        return _record_outcome(db, draft_id, user, "execution_unknown", error=UNKNOWN_MESSAGE)
    except Exception:
        return _record_outcome(db, draft_id, user, "execution_unknown", error=UNKNOWN_MESSAGE)

    # Local persistence failures leave the durable claim available for reconciliation.
    return _record_outcome(db, draft_id, user, "executed", result=result)


@router.post("/{draft_id}/reconcile", response_model=ActionDraftConfirmResponse)
async def reconcile_action_draft(
    draft_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("draft:approve")),
) -> dict:
    draft = _get_draft(db, draft_id)
    if draft.draft_type.lower() not in COMMENT_TYPES:
        raise HTTPException(status_code=400, detail="请在 GitHub 目标页面核对该草稿")
    if draft.status == "executed":
        return {"draft": draft, "audit_id": None}
    if draft.status == "executing":
        # Expired claims may be reconciled, but are never opened for a second POST.
        started_at = datetime.fromisoformat(draft.meta["execution_started_at"])
        if datetime.now(timezone.utc) - started_at < EXECUTION_REVIEW_DELAY:
            raise HTTPException(status_code=409, detail="草稿仍在执行，请稍后核对")
        outcome = _record_outcome(
            db, draft_id, user, "execution_unknown", operation="reconcile",
            from_statuses=("executing",), error=UNKNOWN_MESSAGE,
        )
        draft = outcome["draft"]
        if draft.status == "executed":
            return outcome
    if draft.status != "execution_unknown":
        raise HTTPException(status_code=400, detail="只有待核对草稿可以核对")

    target = draft.meta.get("execution_comment_target")
    if not target:
        return {"draft": draft, "audit_id": None}
    repo = db.get(Repository, draft.repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="未找到仓库")
    client = _github_client(repo)
    if client.base_url != target["base_url"]:
        raise HTTPException(status_code=409, detail="GitHub 地址已变更，请在原评论页面人工核对")
    db.rollback()

    marker = _comment_marker(draft_id)

    def matches(comment: dict) -> bool:
        author = comment.get("user") or {}
        body = comment.get("body")
        return (
            isinstance(author, dict) and author.get("id") == target["author_id"]
            and isinstance(body, str) and body.rstrip().endswith(f"\n\n{marker}")
            and bool(comment.get("id"))
        )

    path = f"/repos/{target['owner']}/{target['repo']}/issues/{target['number']}/comments"
    try:
        comments = await client.get_paginated(path, include=matches)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="暂时无法查询 GitHub 评论，请稍后核对") from exc
    if not comments.complete or len(comments) != 1:
        return {"draft": _get_draft(db, draft_id), "audit_id": None}
    return _record_outcome(
        db, draft_id, user, "executed", operation="reconcile",
        from_statuses=("execution_unknown",), result=comments[0],
    )
