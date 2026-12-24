from pathlib import Path
import uuid

from backend.rag.ocr import extract_document_pages
from backend import database


def test_text_extraction_preserves_page_like_metadata(tmp_path):
    document = Path(tmp_path) / "notes.txt"
    document.write_text("A research note.", encoding="utf-8")

    assert extract_document_pages(document) == [
        {"page": 1, "text": "A research note."}
    ]


def test_html_extraction_strips_markup(tmp_path):
    document = Path(tmp_path) / "paper.html"
    document.write_text(
        "<html><body><h1>Title</h1><p>Evidence.</p></body></html>",
        encoding="utf-8",
    )

    pages = extract_document_pages(document)

    assert pages[0]["page"] == 1
    assert pages[0]["text"] == "Title Evidence."


def test_unsupported_extension_is_rejected(tmp_path):
    document = Path(tmp_path) / "paper.csv"
    document.write_text("a,b", encoding="utf-8")

    try:
        extract_document_pages(document)
    except ValueError as error:
        assert "Unsupported document type" in str(error)
    else:
        raise AssertionError("Unsupported document type was accepted")


def test_upload_job_status_is_persistent(tmp_path, monkeypatch):
    database_path = Path(tmp_path) / "jobs.db"
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)
    database.initialize_database()
    job_id = str(uuid.uuid4())

    database.create_upload_job(job_id, "paper-1")
    database.update_upload_job(
        job_id,
        "completed",
        result={"paper": {"id": "paper-1"}},
    )

    assert database.get_upload_job(job_id)["status"] == "completed"
    assert database.get_upload_job(job_id)["result"]["paper"]["id"] == "paper-1"
