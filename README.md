# Parakh AI

**Know before you trust.** Parakh AI checks whether an image, audio clip, video or piece of text
shows signs of being AI-generated or manipulated, and says "Inconclusive" when it is not sure.

Current state: **Stage 2 (uploads and mock results)**. You can upload a file, follow the job and
read a result page. **The results are made up: no model analyses anything yet.** See
[docs/results/stage2.md](docs/results/stage2.md).

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) (running) and GNU Make.

```
make up
```

Then open <http://localhost>. The first run takes several minutes while images download.

Without Make: copy `.env.example` to `.env`, then run `docker compose up -d --build --wait`.

| Command | What it does |
|---|---|
| `make up` | Build and start everything |
| `make down` | Stop everything (data is kept) |
| `make logs` | Follow the logs |
| `make ps` | Show service health |

## Development

Needs Python 3.11 and Node 24. Create and activate a virtual environment, then:

```
make install
make lint
make test
```

`make test` runs the backend tests in a container, with FFmpeg and a disposable database, then the
frontend tests.

The browser journeys need the running app and a higher upload limit: set
`ANALYZE_RATE_LIMIT=500/hour` in `.env`, run `make up`, then:

```
cd tests/e2e
npm ci
npx playwright install chromium
npm test
```

After changing the API, regenerate the frontend's types with
`python scripts/export_openapi.py` and `npm --prefix frontend run gen:api`.

`npm --prefix frontend run dev` serves the frontend with live reload and forwards `/api` to the
running stack.

Outside the container, database tests are skipped unless `TEST_DATABASE_URL` points to a
**disposable** PostgreSQL database: the tests drop every table in it.

## Layout

| Folder | Contents |
|---|---|
| `frontend/` | React and TypeScript web app |
| `backend/` | FastAPI app, workers, database migrations |
| `ml/` | One package per detector, plus the shared decision layer |
| `bot/` | Telegram bot |
| `deploy/` | Nginx, Prometheus, Grafana |
| `datasets/` | Manifests only |
| `tests/` | Backend and ML tests |
| `docs/` | Documentation and stage results |
