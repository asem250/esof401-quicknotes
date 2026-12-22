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

## Monitoring with Prometheus and Grafana

Docker Compose starts the API, Prometheus, Grafana, Loki and Grafana Alloy together.

| Service | URL |
|---------|-----|
| QuickNotes API | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |
| Metrics | http://localhost:8000/metrics |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

Prometheus collects application metrics every 5 seconds.

After signing in to Grafana, open Dashboards and select
**QuickNotes API Monitoring - Asem Abdelmaksoud**.

The dashboard and Prometheus data source are loaded automatically.

The dashboard displays three panels:

- QuickNotes API Status
- HTTP Requests by Status
- Average Response Time

## Generate Test Traffic

Run the following command in Windows PowerShell.

```powershell
foreach ($path in "notes","notes","notes","notes","notes","notes/9999","notes/9999","test-error") {
    curl.exe -sS -o NUL -w "%{http_code} $path\n" "http://localhost:8000/$path"
}
```

This generates five successful requests, two missing-note
responses and one intentional server error.

Wait 10–15 seconds and check the Grafana dashboard.
Request counts and average response time are cumulative
since the application started.

## Centralized Logging with Loki and Grafana Alloy

QuickNotes generates structured JSON logs containing the timestamp,
log level, student name, request path, HTTP status code and response time.

Grafana Alloy collects these logs from a shared Docker volume
and forwards them to Loki for storage and searching.

The Loki data source is automatically configured in Grafana.

### Search Application Logs

1. Open Grafana at http://localhost:3000.
2. Navigate to Explore.
3. Select Loki as the data source.
4. Switch to Code mode.
5. Run the following LogQL query.

```logql
{job="quicknotes"} |= "Request completed" != "/health" != "/metrics"
```

This query displays completed application requests and excludes
routine health checks and Prometheus scraping requests.

### Filter Error Logs

```logql
{job="quicknotes", level="ERROR"} |= "Request completed"
```

After running the test traffic commands above, the expected
results for each batch are:

| Log Level | HTTP Status | Requests |
|-----------|-------------|----------|
| INFO | 200 | 5 |
| WARNING | 404 | 2 |
| ERROR | 500 | 1 |

Application log files rotate at 5 MiB, with two backup files retained.
Docker volumes preserve Loki data and Alloy's reading position
when containers are recreated.

## Continuous Integration

GitHub Actions automatically runs on every push.

The pipeline performs three main stages:

1. Build and check the Python application.
2. Run six automated tests using pytest.
3. Build the Docker image.

## Stop All Services

```bash
docker compose down
```

To start the services again, run:

```bash
docker compose up -d
```
