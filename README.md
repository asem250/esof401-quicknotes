# QuickNotes Study API (ESOF401)

A lightweight FastAPI service for storing course study notes with structured JSON logging and automated tests.

Notes are stored in memory. Restarting the app brings back the original ESOF401 example and removes any notes you added.

## Run Locally

Use Python 3.12 in a virtual environment. From the repository root, run:

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run Tests
```bash
python -m pytest -v
```

## Run with Docker

Stop the local server first. Both versions use port 8000.

```bash
docker compose up --build -d
docker compose ps
```

Once running, open:
- Health check: http://localhost:8000/health
- Interactive API docs: http://localhost:8000/docs

In the interactive docs, try `POST /notes` with this example:

```json
{
  "course": "math101",
  "title": "Vectors",
  "content": "Two perpendicular vectors have a zero dot product."
}
```

Open [the filtered list](http://localhost:8000/notes?course=math101) to check that the new note is there. The course code is stored as `MATH101`. Use the ID from the response to delete it with `DELETE /notes/{note_id}`.

To check the log levels, request `GET /health` (200), `GET /notes/9999` (404 on a fresh run) and `GET /test-error` (deliberate 500). Then run:

```bash
docker compose logs --tail 30 app
```

Look for `Request completed` with `INFO`, `WARNING` and `ERROR`. A single request can produce more than one log entry.

To stop the container:
```bash
docker compose down
```
