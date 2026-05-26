.PHONY: up down ps logs db-psql venv \
        sdk-install sdk-test sdk-lint \
        backend-install backend-migrate backend-run backend-test backend-lint backend-up \
        frontend-install frontend-run frontend-up \
        example-langchain example-openai

VENV := .venv
UV := uv
PYTHON := $(VENV)/bin/python

# ─── Venv ──────────────────────────────────────────────────────────────

venv:
	$(UV) venv $(VENV) --python 3.12

# ─── Docker ──────────────────────────────────────────────────────────────

up:
	docker compose up -d
	@echo "Postgres: localhost:5432 (db=genaiops user=postgres pass=dev)"
	@echo "Phoenix:  http://localhost:6006"

down:
	docker compose down

ps:
	docker compose ps

logs:
	docker compose logs -f

db-psql:
	docker exec -it genaiops-postgres psql -U postgres -d genaiops

# ─── SDK ─────────────────────────────────────────────────────────────────

sdk-install: venv
	$(UV) pip install -e "sdk/[langchain,openai,anthropic,dev]" -p $(VENV)
	$(UV) pip install langchain-openai -p $(VENV)

sdk-test:
	cd sdk && $(CURDIR)/$(PYTHON) -m pytest

sdk-lint:
	cd sdk && $(CURDIR)/$(PYTHON) -m ruff check . && $(CURDIR)/$(PYTHON) -m mypy src/genaiops_sdk

# ─── Backend ─────────────────────────────────────────────────────────────

backend-install: venv
	$(UV) pip install -e "platform/backend/[dev]" -p $(VENV)

backend-migrate:
	cd platform/backend && $(CURDIR)/$(PYTHON) -m alembic upgrade head

backend-run:
	cd platform/backend && $(CURDIR)/$(PYTHON) -m uvicorn app.main:app --reload

backend-up: up backend-install backend-migrate backend-run

backend-test:
	cd platform/backend && $(CURDIR)/$(PYTHON) -m pytest

backend-lint:
	cd platform/backend && $(CURDIR)/$(PYTHON) -m ruff check . && $(CURDIR)/$(PYTHON) -m mypy app

# ─── Frontend ────────────────────────────────────────────────────────────

frontend-install:
	cd platform/frontend && npm install

frontend-run:
	cd platform/frontend && npm run dev

frontend-up: frontend-install frontend-run

# ─── Examples ────────────────────────────────────────────────────────────

example-langchain:
	$(PYTHON) examples/langchain_example.py

example-openai:
	$(PYTHON) examples/openai_example.py
