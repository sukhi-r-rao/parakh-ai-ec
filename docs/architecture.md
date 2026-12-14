# Architecture

```
React web app ─┐
               ├─> Nginx ─> FastAPI ─┬─> PostgreSQL   users, analyses, results
Telegram bot ──┘                     ├─> MinIO        uploaded files and assets
                                     └─> Redis ─┬─> worker-fast    text, image
                                                └─> worker-heavy   audio, video
```

Clients talk only to the API. Every model runs in a worker.

## Running in Stage 1

`nginx`, `api`, `worker-fast`, `worker-heavy`, `postgres`, `redis`, `minio`. Each has a health
check and restarts unless stopped. The API applies database migrations and creates the private
storage bucket when it starts.

`beat`, `bot`, `prometheus` and `grafana` are added when they have work to do.

## Health

`GET /api/v1/health`

| Situation | Response |
|---|---|
| Everything up | 200, `"status": "ok"` |
| A worker down | 200, `"status": "degraded"` |
| Database or Redis down | 503, `SERVICE_UNAVAILABLE` |

## Decisions that differ from, or add to, the specification

These need the project owner's approval.

| Item | Decision | Reason |
|---|---|---|
| MinIO image | Chainguard's build of MinIO, pinned by digest | MinIO stopped publishing its own images. Same software, different publisher. |
| React Router | Version 7 | Version 8 requires React 19; the specification fixes React 18. |
| Id prefixes | `fi_` files, `fb_` feedback, `md_` models, `al_` audit log | The specification names only `us_`, `an_` and `jb_`. |
| Extra files | `app/config.py`, `api/v1/health.py`, `services/health.py` | Homes for settings and the health check. |

## Open questions about the specification

1. The bot's `/delete` removes all analyses from a chat, but no column records which chat an
   analysis came from. Suggested: a nullable `chat_hash` on `analyses`.
2. Users may allow their file to be used to improve detection, but originals are deleted after
   24 hours and no column records the permission. Suggested: a `training_consent` column on
   `feedback`, and copy the file to separate storage when consent is given.
3. The progress page has a cancel link, but the API has no cancel endpoint. Suggested:
   `DELETE /analyses/{id}` also cancels a queued or running job.
