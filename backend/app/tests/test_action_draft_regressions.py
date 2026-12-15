import asyncio
import json
import os
import threading
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from app.api.routes import action_drafts
from app.core.config import settings
from app.core.security import encrypt_token
from app.db.models import ActionDraft, AuditLog, Base, Repository, User


COMMENTS_PATH = "/repos/acme/demo/issues/42/comments"
COMMENT_URL = "https://github.com/acme/demo/issues/42#issuecomment-109"


@pytest.fixture(params=["sqlite", "postgresql"])
def drafts(request, tmp_path):
    schema = None
    if request.param == "postgresql":
        url = os.getenv("DEVFLOW_TEST_POSTGRES_URL")
        if not url:
            pytest.skip("Set DEVFLOW_TEST_POSTGRES_URL to test the configured PostgreSQL database")
        schema = "action_drafts_" + uuid4().hex
        engine = create_engine(url, execution_options={"schema_translate_map": {None: schema}})
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    else:
        engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'drafts.db'}")
    factory = sessionmaker(bind=engine)
    try:
        Base.metadata.create_all(engine)
        with factory() as db:
            repo = Repository(
                owner="acme",
                name="demo",
                full_name="acme/demo",
                github_token_encrypted=encrypt_token("test-token", settings.token_encryption_key),
            )
            first = User(name="First maintainer", role="maintainer")
            second = User(name="Second maintainer", role="maintainer")
            db.add_all([repo, first, second])
            db.flush()
            draft = ActionDraft(
                repo_id=repo.id,
                draft_type="issue_comment",
                target_type="issue",
                content="I checked the issue.",
                meta={"issue_number": 42},
            )
            db.add(draft)
            db.flush()
            ids = draft.id, first.id, second.id
            db.commit()
        yield factory, ids
    finally:
        if schema:
            with engine.begin() as connection:
                connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


@pytest.fixture
def github_transport(monkeypatch):
    client = httpx.AsyncClient

    def install(handle):
        monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client(transport=httpx.MockTransport(handle), **kwargs))

    return install


def github_comment(body):
    return {"id": 109, "html_url": COMMENT_URL, "body": body, "user": {"id": 22, "login": "devflow"}}


@pytest.mark.asyncio
async def test_two_confirmations_that_read_pending_concurrently_make_one_post(drafts, github_transport, monkeypatch):
    factory, (draft_id, first_id, second_id) = drafts
    both_prepared = threading.Barrier(2, timeout=5)
    prepare = action_drafts._prepare_github_draft
    posted = []

    def wait_after_read(*args):
        command = prepare(*args)
        both_prepared.wait()
        return command

    def handle(request):
        if request.method == "GET" and request.url.path == "/user":
            return httpx.Response(200, json={"id": 22, "login": "devflow"})
        assert request.method == "POST" and request.url.path == COMMENTS_PATH
        body = json.loads(request.content)["body"]
        posted.append(body)
        return httpx.Response(201, json=github_comment(body))

    def confirm_in_own_thread(user_id):
        async def confirm():
            with factory() as db:
                try:
                    result = await action_drafts.confirm_action_draft(draft_id, db, db.get(User, user_id))
                except HTTPException as conflict:
                    return conflict.status_code
                return result["draft"].status

        return asyncio.run(confirm())

    monkeypatch.setattr(action_drafts, "_prepare_github_draft", wait_after_read)
    github_transport(handle)
    results = await asyncio.gather(*(asyncio.to_thread(confirm_in_own_thread, user_id) for user_id in (first_id, second_id)))
    assert results.count("executed") == 1
    assert results.count(400) == 1
    assert posted == [f"I checked the issue.\n\n<!-- devflow-draft:{draft_id} -->"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("competing_action", "expected_status"), [
    ("confirm_action_draft", 400),
    ("cancel_action_draft", 400),
    ("reconcile_action_draft", 409),
])
async def test_only_first_maintainer_can_claim_pending_draft(drafts, github_transport, competing_action, expected_status):
    factory, (draft_id, first_id, second_id) = drafts
    entered = asyncio.Event()
    finish = asyncio.Event()
    requests = []

    async def handle(request):
        if request.method == "GET" and request.url.path == "/user":
            return httpx.Response(200, json={"id": 22, "login": "devflow"})
        assert request.method == "POST" and request.url.path == COMMENTS_PATH
        requests.append(request)
        entered.set()
        if len(requests) == 1:
            await finish.wait()
        return httpx.Response(201, json=github_comment(json.loads(request.content)["body"]))

    github_transport(handle)
    with factory() as first_db:
        first = first_db.get(User, first_id)
        task = asyncio.create_task(action_drafts.confirm_action_draft(draft_id, first_db, first))
        try:
            await asyncio.wait_for(entered.wait(), timeout=3)
            with factory() as second_db:
                recorded = second_db.scalars(
                    select(AuditLog.status).where(AuditLog.action == "action_draft.confirm.issue_comment")
                ).all()
                assert recorded == ["executing"]
                second = second_db.get(User, second_id)
                with pytest.raises(HTTPException) as conflict:
                    await getattr(action_drafts, competing_action)(draft_id, second_db, second)
            assert conflict.value.status_code == expected_status
        finally:
            finish.set()
            result = await asyncio.wait_for(task, timeout=3)
        assert result["draft"].status == "executed"
        assert result["draft"].confirmed_by == first_id

    with factory() as db:
        assert len(requests) == 1
        assert db.get(ActionDraft, draft_id).status == "executed"
        audits = db.scalars(select(AuditLog)).all()
        assert not any(audit.action == "action_draft.cancel" for audit in audits)
        assert len([audit for audit in audits if audit.action == "action_draft.confirm.issue_comment" and audit.status == "success"]) == 1


@pytest.mark.asyncio
async def test_comment_created_before_timeout_is_recovered_from_second_page(drafts, github_transport):
    factory, (draft_id, first_id, second_id) = drafts
    posted = []
    pages = []

    def handle(request):
        if request.method == "GET" and request.url.path == "/user":
            return httpx.Response(200, json={"id": 22, "login": "devflow"})
        assert request.url.path == COMMENTS_PATH
        if request.method == "POST":
            posted.append(github_comment(json.loads(request.content)["body"]))
            raise httpx.ReadTimeout("GitHub committed before the reply was lost", request=request)
        pages.append(request.url.params.get("page"))
        if request.url.params.get("page") == "2":
            return httpx.Response(200, json=posted)
        next_page = request.url.copy_merge_params({"page": "2"})
        other_comment = {**github_comment("I checked the issue."), "id": 108}
        return httpx.Response(200, headers={"Link": f'<{next_page}>; rel="next"'}, json=[other_comment])

    github_transport(handle)
    with factory() as db:
        result = await action_drafts.confirm_action_draft(draft_id, db, db.get(User, first_id))
        assert result["draft"].status == "execution_unknown"
        assert result["draft"].content == "I checked the issue."
        assert str(draft_id) in posted[0]["body"]

    with factory() as db:
        reconciled = await action_drafts.reconcile_action_draft(draft_id, db, db.get(User, second_id))
        assert reconciled["draft"].status == "executed"
        assert reconciled["draft"].confirmed_by == first_id
        assert reconciled["draft"].execution_result["id"] == 109
        assert reconciled["draft"].execution_result["html_url"] == COMMENT_URL
        assert reconciled["audit_id"]

    assert len(posted) == 1
    assert pages == [None, "2"]


@pytest.mark.asyncio
async def test_unknown_result_cannot_be_reposted_when_lookup_has_no_match(drafts, github_transport):
    factory, (draft_id, first_id, _) = drafts
    posts = []

    def handle(request):
        if request.method == "GET" and request.url.path == "/user":
            return httpx.Response(200, json={"id": 22, "login": "devflow"})
        assert request.url.path == COMMENTS_PATH
        if request.method == "POST":
            posts.append(request)
            return httpx.Response(502, json={"message": "Bad gateway"})
        copied_comment = github_comment(json.loads(posts[0].content)["body"])
        copied_comment["user"] = {"id": 71, "login": "some-other-person"}
        return httpx.Response(200, json=[copied_comment])

    github_transport(handle)
    with factory() as db:
        result = await action_drafts.confirm_action_draft(draft_id, db, db.get(User, first_id))
        assert result["draft"].status == "execution_unknown"
    with factory() as db:
        result = await action_drafts.reconcile_action_draft(draft_id, db, db.get(User, first_id))
        assert result["draft"].status == "execution_unknown"
    with factory() as db:
        with pytest.raises(HTTPException):
            await action_drafts.confirm_action_draft(draft_id, db, db.get(User, first_id))
    assert len(posts) == 1


@pytest.mark.asyncio
async def test_cancelled_draft_cannot_be_confirmed(drafts, github_transport):
    factory, (draft_id, first_id, second_id) = drafts
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(500)

    github_transport(handle)
    with factory() as db:
        cancelled = await action_drafts.cancel_action_draft(draft_id, db, db.get(User, first_id))
        assert cancelled.status == "cancelled"
    with factory() as db:
        with pytest.raises(HTTPException) as conflict:
            await action_drafts.confirm_action_draft(draft_id, db, db.get(User, second_id))
        assert conflict.value.status_code == 400
    assert calls == []


@pytest.mark.asyncio
async def test_stale_claim_can_be_reconciled_after_execution_commit_fails(drafts, github_transport, monkeypatch):
    factory, (draft_id, first_id, _) = drafts
    posted = []

    def handle(request):
        if request.method == "GET" and request.url.path == "/user":
            return httpx.Response(200, json={"id": 22, "login": "devflow"})
        assert request.url.path == COMMENTS_PATH
        if request.method == "POST":
            posted.append(github_comment(json.loads(request.content)["body"]))
            return httpx.Response(201, json=posted[-1])
        return httpx.Response(200, json=posted)

    github_transport(handle)
    with factory() as db:
        real_commit = db.commit

        def fail_final_commit():
            if posted:
                raise RuntimeError("simulated local write failure")
            real_commit()

        monkeypatch.setattr(db, "commit", fail_final_commit)
        with pytest.raises(RuntimeError, match="simulated local write failure"):
            await action_drafts.confirm_action_draft(draft_id, db, db.get(User, first_id))
    with factory() as db:
        draft = db.get(ActionDraft, draft_id)
        assert draft.status == "executing"
        earlier = datetime.now(timezone.utc) - timedelta(minutes=15)
        draft.meta = {**draft.meta, "execution_started_at": earlier.isoformat()}
        draft.updated_at = earlier
        db.commit()
    with factory() as db:
        reconciled = await action_drafts.reconcile_action_draft(draft_id, db, db.get(User, first_id))
        assert reconciled["draft"].status == "executed"
        assert reconciled["draft"].execution_result["id"] == 109
    assert len(posted) == 1


@pytest.mark.asyncio
async def test_github_validation_rejection_records_definite_failure(drafts, github_transport):
    factory, (draft_id, first_id, _) = drafts

    def handle(request):
        if request.method == "GET" and request.url.path == "/user":
            return httpx.Response(200, json={"id": 22, "login": "devflow"})
        assert request.method == "POST" and request.url.path == COMMENTS_PATH
        return httpx.Response(422, json={"message": "Validation Failed"})

    github_transport(handle)
    with factory() as db:
        result = await action_drafts.confirm_action_draft(draft_id, db, db.get(User, first_id))
        assert result["draft"].status == "failed"
        assert db.get(AuditLog, result["audit_id"]).status == "failed"


@pytest.mark.asyncio
async def test_unverified_github_identity_stops_before_comment_post(drafts, github_transport):
    factory, (draft_id, first_id, _) = drafts
    calls = []

    def handle(request):
        calls.append((request.method, request.url.path))
        return httpx.Response(401, json={"message": "Bad credentials"})

    github_transport(handle)
    with factory() as db:
        result = await action_drafts.confirm_action_draft(draft_id, db, db.get(User, first_id))
        assert result["draft"].status == "failed"
        assert db.get(AuditLog, result["audit_id"]).status == "failed"
    assert calls == [("GET", "/user")]
