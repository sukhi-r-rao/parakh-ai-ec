# Commands must work in both sh and Windows cmd, so keep them to single programs.
COMPOSE = docker compose
PYTHON ?= python

.PHONY: up down logs ps install test e2e lint format lock

# Creates .env from the example on the first run only.
.env:
	$(file >.env,$(file <.env.example))

up: .env
	$(COMPOSE) up -d --build --wait

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f --tail=100

ps:
	$(COMPOSE) ps

# For development outside Docker. Activate a Python 3.11 virtual environment first.
install:
	$(PYTHON) -m pip install -r backend/requirements-dev.txt
	npm --prefix frontend ci

test:
	$(COMPOSE) run --rm --build tests
	npm --prefix frontend test

# Browser journeys. Needs `make up` with a raised ANALYZE_RATE_LIMIT in .env.
e2e:
	npm --prefix tests/e2e test

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m black --check .
	$(PYTHON) -m mypy backend ml/common
	npm --prefix frontend run lint
	npm --prefix frontend run typecheck

format:
	$(PYTHON) -m ruff check --fix .
	$(PYTHON) -m black .
	npm --prefix frontend run format

# Re-pin Python dependencies after editing a .in file. Needs: pip install uv
lock:
	uv pip compile --universal --python-version 3.11 backend/requirements.in -o backend/requirements.txt
	uv pip compile --universal --python-version 3.11 backend/requirements-dev.in -c backend/requirements.txt -o backend/requirements-dev.txt
