# Image shared by the API and the workers. Build from the repository root.
FROM python:3.11-slim AS dependencies

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/srv/backend:/srv

# FFmpeg decodes uploads; libmagic identifies them from their bytes; Pango and a font draw
# the PDF reports.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ffmpeg libmagic1 libpango-1.0-0 libpangoft2-1.0-0 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --default-timeout=120 --retries=10 -r requirements.txt
RUN useradd --system --uid 10001 parakh

# Test image: the dependencies plus development tools. `make test` mounts the
# source into it, so a code change does not rebuild anything.
FROM dependencies AS test
COPY backend/requirements-dev.txt ./requirements-dev.txt
RUN pip install --no-cache-dir --default-timeout=120 --retries=10 -r requirements-dev.txt

# The model workers' dependencies (PyTorch on CPU). Installed before the source is copied,
# so a code change does not download them again.
FROM dependencies AS model-dependencies
RUN pip install --no-cache-dir --default-timeout=300 --retries=10 torch \
        --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir --default-timeout=300 --retries=10 \
        "transformers>=4.57" "opencv-python-headless>=4.10,<5"

# Used by docker-compose.models.yml.
FROM model-dependencies AS models
COPY backend ./backend
COPY ml ./ml
USER parakh
WORKDIR /srv/backend

FROM dependencies AS runtime
COPY backend ./backend
COPY ml ./ml
USER parakh
WORKDIR /srv/backend

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
