import asyncio
import hashlib
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi import BackgroundTasks, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes.rag import upload_document
from app.core.config import settings
from app.db.models import Base, Document, KnowledgeSourceDocument, Repository
from app.services.rag import document_processing as processing

ORIGINAL = "timeout=30".encode("utf-8-sig")


@pytest.fixture
def queued_document(tmp_path, monkeypatch):
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(processing, "SessionLocal", sessions)
    monkeypatch.setattr(processing, "MAX_DOCUMENT_BYTES", len(ORIGINAL))
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    monkeypatch.setattr(settings, "embedding_provider", "deterministic")
    monkeypatch.setattr(settings, "milvus_enabled", False)

    with sessions() as db:
        repo = Repository(owner="team", name="demo", full_name="team/demo")
        db.add(repo)
        db.commit()
        upload = UploadFile(file=BytesIO(ORIGINAL), filename="config.txt")
        result = asyncio.run(upload_document(repo.id, BackgroundTasks(), upload, db))
        path = Path(db.get(KnowledgeSourceDocument, result.id).stored_path)
    yield result.id, path
    engine.dispose()


def test_unchanged_file_at_size_limit_is_indexed(queued_document) -> None:
    document_id, _ = queued_document
    processing.process_knowledge_document(document_id)

    with processing.SessionLocal() as db:
        source = db.get(KnowledgeSourceDocument, document_id)
        assert source.status == "completed", source.error_message
        chunk = db.query(Document).one()
        assert chunk.content == "timeout=30"
        assert chunk.meta["checksum"] == hashlib.sha256(ORIGINAL).hexdigest()


@pytest.mark.parametrize(
    ("replacement", "error"),
    [
        (ORIGINAL.replace(b"30", b"60"), "文件内容与上传时不一致，请重新上传"),
        (ORIGINAL + b"0", f"knowledge file exceeds the {len(ORIGINAL)} byte limit"),
    ],
    ids=["same-size-replacement", "size-limit-first"],
)
def test_changed_file_is_rejected_before_extraction(queued_document, replacement, error, monkeypatch) -> None:
    document_id, path = queued_document
    path.write_bytes(replacement)
    extract = Mock(wraps=processing.extract_text)
    monkeypatch.setattr(processing, "extract_text", extract)

    processing.process_knowledge_document(document_id)

    extract.assert_not_called()
    with processing.SessionLocal() as db:
        source = db.get(KnowledgeSourceDocument, document_id)
        assert source.status == "failed"
        assert source.error_message == error
        assert source.checksum == hashlib.sha256(ORIGINAL).hexdigest()
        assert db.query(Document).count() == 0
