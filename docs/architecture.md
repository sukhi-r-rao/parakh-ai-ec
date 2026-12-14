# Architecture

```
React web app ─┐
               ├─> Nginx ─> FastAPI ─┬─> PostgreSQL   users, analyses, results
Telegram bot ──┘                     ├─> MinIO        uploaded files and assets
                                     └─> Redis ─┬─> worker-fast    text, image
                                                └─> worker-heavy   audio, video
```

Clients talk only to the API. Every model runs in a worker.

## Running services

`nginx`, `api`, `worker-fast`, `worker-heavy`, `beat`, `postgres`, `redis`, `minio`. Each has a health
check and restarts unless stopped. The API applies database migrations and creates the private
storage bucket when it starts.

`bot`, `prometheus` and `grafana` are added when they have work to do.

## An upload, step by step

1. Nginx caps the request size. The API checks the extension, sniffs the type from the bytes and
   decodes the whole file. All three must agree.
2. The file goes to private storage under `<analysis_id>/<kind>/<ulid>.<ext>`.
3. An analysis and a job are written, and a task is queued (`fast` or `heavy`).
4. Text and images wait up to 15 seconds and return the result (200). Otherwise 202, and the
   client polls `/jobs/{id}`.
5. Only the holder of the access token can read, download or delete the analysis.
6. `beat` deletes expired files every 15 minutes.

The detectors are **mock** until Stages 4 to 7: see `backend/app/services/mock_detectors.py`.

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
| Extra files | `app/config.py`, `api/v1/health.py`, `services/health.py`, `limits.yaml` and similar | Homes for settings, limits, the queue and mock detectors. |
| Extra endpoint | `GET /limits` | So the frontend and backend enforce the same limits from one file. |
| Create response | `analysis_id`, `job_id`, `access_token`, and `result` when ready | The specification does not fix its shape. |
| Wrong token | 404, the same as a missing analysis | So ids cannot be probed. |
| Where uploads are decoded | In the API container, as a non-root user with CPU and memory limits | Section 19 says the worker, but journey F needs the error at upload time. |
| Network during decoding | FFmpeg is limited to local files and one demuxer; there is no network namespace | A namespace needs extra container privileges. |
| Cancel | `DELETE /analyses/{id}` | The progress page needs cancel and the API table has no endpoint for it. |
| Fusion gap | "No strong indicators" plus "Inconclusive" gives Inconclusive | Section 13.4 does not cover this case. |
| Voice check headline | The message of the section 8.4 table; coloured only for a detection | A green headline could reassure someone who is being scammed. |
| Manifest column 8 | `speaker_or_identity` | The column list wraps mid-name in the specification; its example rows have 11 values. |
| ASVspoof 2019 LA splits | Its official train, dev and eval sets are used as train, validation and test | Re-splitting would make the published targets incomparable. |
| Held-out generator | Its whole group goes to test, out of training and validation | Keeps both section 7 split rules true at once. |
| Video | Deferred by the project owner on 14 December 2026 | No academic email for two of the request forms. It is still a required module. |
| Stage 3 gate, speakers | Speakers come from open speech datasets; nobody is recorded. Approved by the project owner on 14 December 2026 | Replaces "at least 10 consented speakers recorded". Each dataset's terms must allow voice cloning, which is still to be checked. |

## Open questions about the specification

1. The bot's `/delete` removes all analyses from a chat, but no column records which chat an
   analysis came from. Suggested: a nullable `chat_hash` on `analyses`.
2. Users may allow their file to be used to improve detection, but originals are deleted after
   24 hours and no column records the permission. Suggested: a `training_consent` column on
   `feedback`, and copy the file to separate storage when consent is given.
3. Behind the Docker proxy every local visitor shares one IP address, so they share one upload
   limit. With the Cloudflare tunnel, the visitor's address must be read from its header.
