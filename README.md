# Parakh AI

**Know before you trust.** Parakh AI checks whether an image, audio clip, video or piece of text
shows signs of being AI-generated or manipulated, and says "Inconclusive" when it is not sure.

Current state: **Stage 1 (foundations)**. The app starts and reports its health. It does not
analyse anything yet. See [docs/results/stage1.md](docs/results/stage1.md).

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

`npm --prefix frontend run dev` serves the frontend with live reload and forwards `/api` to the
running stack.

Database tests are skipped unless `TEST_DATABASE_URL` points to a **disposable** PostgreSQL
database: the tests drop every table in it.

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
