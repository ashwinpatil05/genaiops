.PHONY: up down ps logs db-psql \
        sdk-install sdk-test sdk-lint \
        backend-install backend-migrate backend-run backend-test backend-lint backend-up \
        frontend-install frontend-run frontend-up \
        example-langchain example-openai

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

sdk-install:
	cd sdk && uv pip install -e ".[langchain,openai,anthropic,dev]" --python 3.12
	uv pip install langchain-openai --python 3.12

sdk-test:
	cd sdk && uv run --python 3.12 pytest

sdk-lint:
	cd sdk && uv run --python 3.12 ruff check . && uv run --python 3.12 mypy src/genaiops_sdk

# ─── Backend ─────────────────────────────────────────────────────────────

backend-install:
	cd platform/backend && uv pip install -e ".[dev]" --python 3.12

backend-migrate:
	cd platform/backend && uv run --python 3.12 alembic upgrade head

backend-run:
	cd platform/backend && uv run --python 3.12 uvicorn app.main:app --reload

backend-up: up backend-install backend-migrate backend-run

backend-test:
	cd platform/backend && uv run --python 3.12 pytest

backend-lint:
	cd platform/backend && uv run --python 3.12 ruff check . && uv run --python 3.12 mypy app

# ─── Frontend ────────────────────────────────────────────────────────────

frontend-install:
	cd platform/frontend && npm install

frontend-run:
	cd platform/frontend && npm run dev

frontend-up: frontend-install frontend-run

# ─── Examples ────────────────────────────────────────────────────────────

example-langchain:
	uv run --python 3.12 examples/langchain_example.py

example-openai:
	uv run --python 3.12 examples/openai_example.py
