# QuickNotes Study API (ESOF401)

A lightweight FastAPI service for storing course study notes with structured JSON logging and automated tests.

## Run Locally
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run Tests
```bash
python -m pytest -v
```

## Run with Docker
```bash
docker compose up --build -d
```

Once running, open:
- Health check: http://localhost:8000/health
- Interactive API docs: http://localhost:8000/docs

To stop the container:
```bash
docker compose down
```