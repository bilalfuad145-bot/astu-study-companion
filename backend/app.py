"""FastAPI entry point for the local document chatbot."""
from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.config import (
    ALLOWED_EXTENSIONS, BACKEND_URL, MAX_UPLOAD_BYTES, MAX_UPLOAD_SIZE_MB,
    UPLOAD_DIR, GEMINI_API_KEY,
)
from backend.document_store import (
    add_document, find_document, list_documents, remove_document_record,
)
from backend.rag import rag_service
from backend.conversation import small_talk_reply
from backend.schemas import ChatRequest, ChatResponse, DocumentRecord, SourceReference

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ASTU Document Chatbot API",
    description="Upload study files and ask questions grounded in their contents.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


def _safe_filename(filename: str) -> str:
    # Keep only the basename and remove control characters.
    name = Path(filename or "upload").name.replace("\\", "_").replace("/", "_")
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip(" .")
    return name[:180] or "upload"


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "ASTU Document Chatbot",
        "rag_initialized": rag_service.ready,
        "gemini_answer_generation": bool(GEMINI_API_KEY),
    }


@app.get("/documents", response_model=list[DocumentRecord])
def get_documents() -> list[dict]:
    return list_documents()


@app.post("/documents/upload")
async def upload_documents(files: list[UploadFile] = File(...)) -> dict:
    uploaded = []
    failed = []
    for upload in files:
        original_name = _safe_filename(upload.filename or "upload")
        extension = Path(original_name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            failed.append({"file_name": original_name, "error": f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"})
            await upload.close()
            continue

        content = await upload.read(MAX_UPLOAD_BYTES + 1)
        await upload.close()
        if not content:
            failed.append({"file_name": original_name, "error": "The uploaded file is empty."})
            continue
        if len(content) > MAX_UPLOAD_BYTES:
            failed.append({"file_name": original_name, "error": f"File exceeds the {MAX_UPLOAD_SIZE_MB} MB upload limit."})
            continue

        file_id = str(uuid.uuid4())
        stored_path = UPLOAD_DIR / f"{file_id}{extension}"
        try:
            stored_path.write_bytes(content)
            chunk_count = rag_service.add_file(stored_path, file_id, original_name)
            record = {
                "file_id": file_id,
                "file_name": original_name,
                "extension": extension,
                "size_bytes": len(content),
                "indexed_at": datetime.now(timezone.utc).isoformat(),
                "chunk_count": chunk_count,
            }
            add_document(record)
            uploaded.append(record)
        except Exception as exc:
            logger.exception("Failed to index uploaded file %s", original_name)
            stored_path.unlink(missing_ok=True)
            # Remove partially inserted chunks if indexing failed midway.
            try:
                if rag_service.ready:
                    rag_service.delete_file(file_id)
            except Exception:
                logger.exception("Could not clean up partially indexed file %s", original_name)
            failed.append({"file_name": original_name, "error": str(exc)[:500]})
    return {"uploaded": uploaded, "failed": failed}


@app.delete("/documents/{file_id}")
def delete_document(file_id: str) -> dict:
    record = find_document(file_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        deleted_chunks = rag_service.delete_file(file_id)
    except Exception as exc:
        logger.exception("Failed to remove vectors for %s", file_id)
        raise HTTPException(status_code=500, detail=f"Could not remove indexed content: {exc}") from exc
    stored_path = UPLOAD_DIR / f"{file_id}{record.get('extension', '')}"
    stored_path.unlink(missing_ok=True)
    remove_document_record(file_id)
    return {"deleted": True, "file_id": file_id, "deleted_chunks": deleted_chunks}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be blank.")
    # Handle simple conversation locally: greetings and thanks should not
    # trigger embedding, vector search, or a Gemini API call.
    greeting = small_talk_reply(question)
    if greeting is not None:
        return ChatResponse(answer=greeting, sources=[], answer_mode="small-talk")

    try:
        sources = rag_service.search(question, top_k=request.top_k)
        answer, mode = rag_service.answer(
            question,
            [message.model_dump() for message in request.history],
            sources,
        )
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=500, detail=f"Chat request failed: {exc}") from exc

    source_models = [
        SourceReference(citation=index, **source)
        for index, source in enumerate(sources, start=1)
    ]
    return ChatResponse(answer=answer, sources=source_models, answer_mode=mode)
