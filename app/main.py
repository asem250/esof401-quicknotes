import json
import logging
import os
import time
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from typing import Dict, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

STUDENT_NAME = os.getenv("STUDENT_NAME", "Asem Abdelmaksoud")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "service": "quicknotes-api",
            "student": STUDENT_NAME,
            "message": record.getMessage(),
        }
        for key in ("method", "path", "status_code", "duration_ms", "note_id"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        return json.dumps(entry)


logger = logging.getLogger("quicknotes")
logger.setLevel(logging.INFO)
logger.handlers.clear()

console_handler = logging.StreamHandler()
console_handler.setFormatter(JsonFormatter())
logger.addHandler(console_handler)
log_dir = os.getenv("QUICKNOTES_LOG_DIR")
if log_dir:
    os.makedirs(log_dir, exist_ok=True)
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, "app.log"),
        maxBytes=5 * 1024 * 1024,
        backupCount=2,
        encoding="utf-8",
    )
    file_handler.setFormatter(JsonFormatter())
    logger.addHandler(file_handler)

app = FastAPI(title="QuickNotes Study API", version="1.0.0")
START_TIME = time.time()
REQUESTS = Counter(
    "quicknotes_requests_total",
    "API requests by status",
    ["status"]
)

DURATION = Histogram(
    "quicknotes_request_duration_seconds",
    "API request duration in seconds"
)


class NoteInput(BaseModel):
    course: str
    title: str
    content: str


class Note(NoteInput):
    id: int


notes_db: Dict[int, Note] = {
    1: Note(
        id=1,
        course="ESOF401",
        title="Three Pillars of Observability",
        content="Logs, metrics, and traces work together to explain system health.",
    )
}
next_id = 2


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    duration_ms = round(elapsed * 1000, 2)

    if request.url.path not in ("/metrics", "/health"):
        REQUESTS.labels(status=str(response.status_code)).inc()
        DURATION.observe(elapsed)

    if response.status_code >= 500:
        level = logging.ERROR
    elif response.status_code >= 400:
        level = logging.WARNING
    else:
        level = logging.INFO

    logger.log(
        level,
        "Request completed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "notes_count": len(notes_db),
        "owner": STUDENT_NAME,
    }


@app.get("/notes")
def list_notes(course: Optional[str] = None):
    results = list(notes_db.values())
    if course:
        results = [n for n in results if n.course.lower() == course.lower()]
    return results


@app.post("/notes", status_code=201)
def create_note(note_in: NoteInput):
    global next_id
    if not note_in.course.strip() or not note_in.title.strip():
        logger.warning("Rejected note with missing course or title")
        raise HTTPException(status_code=400, detail="Course and title are required")

    note = Note(
        id=next_id,
        course=note_in.course.strip().upper(),
        title=note_in.title.strip(),
        content=note_in.content.strip(),
    )
    notes_db[next_id] = note
    next_id += 1
    logger.info("Created study note", extra={"note_id": note.id})
    return note


@app.get("/notes/{note_id}")
def get_note(note_id: int):
    note = notes_db.get(note_id)
    if not note:
        logger.warning("Note not found", extra={"note_id": note_id})
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.delete("/notes/{note_id}")
def delete_note(note_id: int):
    if note_id not in notes_db:
        logger.warning("Cannot delete missing note", extra={"note_id": note_id})
        raise HTTPException(status_code=404, detail="Note not found")
    del notes_db[note_id]
    logger.info("Deleted study note", extra={"note_id": note_id})
    return {"deleted_id": note_id}


@app.get("/test-error")
def trigger_test_error():
    logger.error("Test 500 error triggered for observability verification")
    return JSONResponse(status_code=500, content={"detail": "Internal test error"})


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
