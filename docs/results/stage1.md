# Stage 1 results: foundations

Date: 14 December 2026. Machine: Windows 11, i5-13420H, 16 GB RAM, Docker 29.3.0.

## Gate

| Requirement | State |
|---|---|
| A fresh clone runs with one command on a second machine | **Not done.** `make up` works on the development machine with new volumes. |
| CI green | **Not done.** The workflow runs on GitHub; its first result has not been recorded here yet. |
| All dataset requests sent | **Not done.** See [dataset_access.md](../dataset_access.md). |

The stage is therefore not finished, and no tag has been created.

## Measured

| Check | Result |
|---|---|
| `make up` | 7 of 7 services healthy |
| `make lint` (ruff, black, mypy, ESLint, Prettier, tsc) | pass |
| Backend tests, including migrations on PostgreSQL 16 | 22 passed |
| Backend coverage (`backend/app`, `ml/common`) | 95% |
| Frontend tests | 4 passed |
| Heavy worker stopped | health reports `degraded` |
| Container users | all application and storage containers run as non-root |
| gitleaks on the project folder | no leaks |
| Page at 360 px width | no horizontal scrolling, no console errors |

One test warning: Starlette marks `httpx` in its test client as deprecated. The specification
names `httpx`, so it is kept.

![Landing page](stage1-landing.png)

## Known limitations

- Nothing can be uploaded or analysed yet.
- The landing page states that uploads are deleted after 24 hours. No uploads exist yet; the
  clean-up task must be built in Stage 2 together with upload.
- `beat`, `bot`, `prometheus` and `grafana` services are not in Docker Compose yet.
- CI does not yet push images or run Playwright end-to-end tests.
- TypeScript types are not yet generated from the OpenAPI schema (Stage 2, with the result schema).
- Python dependencies are pinned for direct and indirect packages; container base images other
  than MinIO are pinned by tag, not digest.
- The storage image is Chainguard's MinIO build, which awaits the project owner's approval
  (see [architecture.md](../architecture.md)).
- The development machine had 35 GB free after this stage; the deployment target asks for 60 GB.
