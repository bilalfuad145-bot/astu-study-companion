"""Small JSON manifest for uploaded documents."""
import json
import threading
from backend.config import MANIFEST_PATH

_lock = threading.RLock()


def list_documents() -> list[dict]:
    with _lock:
        if not MANIFEST_PATH.exists():
            return []
        try:
            data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []


def save_documents(documents: list[dict]) -> None:
    with _lock:
        temporary = MANIFEST_PATH.with_suffix(".tmp")
        temporary.write_text(json.dumps(documents, indent=2, ensure_ascii=False), encoding="utf-8")
        temporary.replace(MANIFEST_PATH)


def add_document(record: dict) -> None:
    documents = list_documents()
    documents.insert(0, record)
    save_documents(documents)


def find_document(file_id: str) -> dict | None:
    return next((item for item in list_documents() if item.get("file_id") == file_id), None)


def remove_document_record(file_id: str) -> None:
    save_documents([item for item in list_documents() if item.get("file_id") != file_id])
