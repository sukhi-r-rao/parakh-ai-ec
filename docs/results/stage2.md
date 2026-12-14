# Stage 2 results: uploads and mock results

Date: 14 December 2026. Machine: Windows 11, i5-13420H, 16 GB RAM, Docker 29.3.0.

**No model analyses anything in this stage.** Every result is made up from a hash of the file and
is marked "Demonstration only" on screen.

## Gate

| Requirement | State |
|---|---|
| All upload test cases pass | **Done.** |
| Mock journeys A to D work end to end | **Done**, on desktop and at 360 px width. |

Stage 1's gate is still open (a run on a second machine; dataset requests). The project owner
chose to start Stage 2 anyway.

## What works

- Upload of text (pasted or `.txt`, `.pdf`, `.docx`), image, audio, voice check and video.
- Checks on extension, content type, full decoding, size, dimensions, duration and word count.
- Job queue with progress, cancel, result page with evidence viewers, delete.
- Anonymous access token, 24-hour expiry, clean-up every 15 minutes, upload rate limit.

## Measured

| Check | Result |
|---|---|
| Backend tests, in the test container with PostgreSQL 16 | 122 passed |
| Backend coverage (`backend/app`, `ml/common`) | 94% |
| Frontend tests | 14 passed |
| Browser journeys A, B, C, D, F and pasted text, desktop and phone | 12 passed (Microsoft Edge) |
| `ruff`, `black`, `mypy`, ESLint, Prettier, `tsc` | pass |
| gitleaks on the project folder | no leaks |

One test warning: Starlette marks `httpx` in its test client as deprecated.

## Problems found and fixed

- A cut-off WebM file was accepted, because FFmpeg only warns about it.
- The app went blank on the second page change in current Edge and Chrome. This was a Stage 1 bug:
  a scroll effect returned the value of `scrollTo`, which is now a Promise.

## Screenshots

![Image result](stage2-image.png)
![Voice check result](stage2-voice-check.png)
![Video result on a phone-sized screen](stage2-video-phone.png)

## Known limitations

- Results say nothing about the file. Heatmaps, spectrograms and thumbnails are drawings.
- Silence, clipping and noise checks arrive in Stage 4; provenance in Stage 5; face detection in
  Stage 7. History, sign-in, PDF report and "Report wrong result" arrive in Stage 8.
- Uploads are decoded in the API container, not in a worker, and FFmpeg's network isolation is a
  protocol allow-list rather than a separate network namespace.
- Behind the Docker proxy all local visitors share one upload limit.
- CI runs the browser journeys on `main` only, not on pull requests. They passed in Chromium there
  after the merge (commit `50c5fa5`).
- Not tested: Firefox, Safari, a real phone, a screen reader, or load.
- `bot`, `prometheus` and `grafana` services are not in Docker Compose yet.

Decisions that need the project owner's approval are listed in
[architecture.md](../architecture.md).
