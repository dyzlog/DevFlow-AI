import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, Document, Issue, Repository, WorkflowRun
from app.schemas.repos import RepoSyncRequest
from app.services.repos_sync import SYNC_BATCH_SIZE, sync_repository


def _db_session():
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


@pytest.mark.asyncio
async def test_sync_repository_persists_facts_without_triggering_rag(monkeypatch) -> None:
    async def fake_list_issues(*_args, **_kwargs):
        return [
            {
                "id": 7800,
                "number": 78,
                "title": "Error: Could not import 'app'.",
                "body": "Realistic issue body",
                "state": "open",
                "labels": [{"name": "bug"}],
                "user": {"login": "contributor"},
                "assignees": [],
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-02T00:00:00Z",
                "closed_at": None,
            }
        ]

    def fail_if_vector_runtime_is_used(*_args, **_kwargs):
        raise AssertionError("GitHub fact sync must not depend on embeddings or Milvus")

    monkeypatch.setattr("app.services.repos_sync.list_issues", fake_list_issues)
    monkeypatch.setattr("app.services.rag.vector_store.embed_texts", fail_if_vector_runtime_is_used)
    monkeypatch.setattr("app.services.rag.vector_store.delete_milvus_documents", fail_if_vector_runtime_is_used)
    monkeypatch.setattr("app.services.rag.vector_store.upsert_milvus_documents", fail_if_vector_runtime_is_used)

    db = _db_session()
    repo = Repository(
        owner="openai",
        name="openai-quickstart-python",
        full_name="openai/openai-quickstart-python",
        provider="github",
        api_base_url="https://api.github.com",
    )
    db.add(repo)
    db.commit()

    result = await sync_repository(
        db,
        repo,
        RepoSyncRequest(sync_pull_requests=False, sync_workflow_runs=False, limit=1),
    )

    issue = db.query(Issue).filter(Issue.repo_id == repo.id).one()
    assert result.status == "completed"
    assert result.synced == {"issues": 1, "pull_requests": 0, "workflow_runs": 0}
    assert issue.number == 78
    assert issue.title == "Error: Could not import 'app'."
    assert db.query(Document).filter(Document.repo_id == repo.id).count() == 0


@pytest.mark.asyncio
async def test_workflow_sync_looks_up_existing_runs_by_batch(monkeypatch) -> None:
    run_count = SYNC_BATCH_SIZE * 2

    async def list_runs(*_args, **_kwargs):
        return [{"id": run_id, "name": f"CI {run_id}"} for run_id in range(1, run_count + 1)]

    async def list_jobs(*_args, **_kwargs):
        return [{"id": 1, "name": "build"}]

    monkeypatch.setattr("app.services.repos_sync.list_workflow_runs", list_runs)
    monkeypatch.setattr("app.services.repos_sync.list_workflow_run_jobs", list_jobs)

    with _db_session() as db:
        repo = Repository(owner="acme", name="demo", full_name="acme/demo")
        other_repo = Repository(owner="acme", name="other", full_name="acme/other")
        db.add_all([repo, other_repo])
        db.flush()
        original = WorkflowRun(repo_id=repo.id, github_run_id=1, name="Previous name", status="completed")
        other_run = WorkflowRun(repo_id=other_repo.id, github_run_id=1, name="Other repository", status="completed")
        older_run = WorkflowRun(repo_id=repo.id, github_run_id=run_count + 1, name="Older run", status="completed")
        db.add_all([original, other_run, older_run])
        db.commit()
        original_id = original.id
        select_bind_counts: list[int] = []

        def count_run_selects(_conn, _cursor, statement, parameters, _context, _executemany):
            if statement.lstrip().upper().startswith("SELECT") and "FROM workflow_runs" in statement:
                select_bind_counts.append(len(parameters))

        engine = db.get_bind()
        event.listen(engine, "before_cursor_execute", count_run_selects)
        try:
            request = RepoSyncRequest(sync_issues=False, sync_pull_requests=False)
            for _ in range(2):
                result = await sync_repository(db, repo, request)
                assert result.synced["workflow_runs"] == run_count
        finally:
            event.remove(engine, "before_cursor_execute", count_run_selects)

        assert select_bind_counts == [SYNC_BATCH_SIZE + 1] * 4
        assert db.query(WorkflowRun).filter_by(repo_id=repo.id).count() == run_count + 1
        assert db.get(WorkflowRun, original_id).name == "CI 1"
        assert db.get(WorkflowRun, original_id).jobs[0]["name"] == "build"
        assert other_run.name == "Other repository"
        assert older_run.name == "Older run"
