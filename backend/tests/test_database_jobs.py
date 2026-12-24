import database
from rag.indexer import PaperIndexer


def test_assistant_job_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "research.db")
    database.initialize_database()

    database.create_assistant_job("assistant-1")
    queued = database.get_assistant_job("assistant-1")
    assert queued["status"] == "queued"

    database.update_assistant_job(
        "assistant-1",
        "completed",
        result={"answer": "grounded"},
    )
    completed = database.get_assistant_job("assistant-1")
    assert completed["status"] == "completed"
    assert completed["result"] == {"answer": "grounded"}


def test_upload_cancellation_only_updates_active_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "research.db")
    database.initialize_database()

    database.create_upload_job("upload-1", "paper-1")
    assert database.cancel_upload_job("upload-1") is True
    assert database.get_upload_job("upload-1")["status"] == "cancelled"
    assert database.cancel_upload_job("upload-1") is False


def test_indexer_status_uses_vector_store_status(monkeypatch):
    class FakeVectorStore:
        def get_status(self):
            return {"healthy": True, "vectors": 1}

    indexer = PaperIndexer.__new__(PaperIndexer)
    indexer.vector_store = FakeVectorStore()

    assert indexer.get_status() == {"healthy": True, "vectors": 1}
