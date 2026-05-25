.PHONY: up down ps logs db-psql \
        sdk-install sdk-test sdk-lint \
        backend-install backend-migrate backend-run backend-test backend-lint \
        frontend-install frontend-run \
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
	cd sdk && pip install -e ".[langchain,openai,anthropic,dev]"

sdk-test:
	cd sdk && pytest

sdk-lint:
	cd sdk && ruff check . && mypy src/genaiops_sdk

# ─── Backend ─────────────────────────────────────────────────────────────

backend-install:
	cd platform/backend && pip install -e ".[dev]"

backend-migrate:
	cd platform/backend && alembic upgrade head

backend-run:
	cd platform/backend && uvicorn app.main:app --reload

backend-test:
	cd platform/backend && pytest

backend-lint:
	cd platform/backend && ruff check . && mypy app

# ─── Frontend ────────────────────────────────────────────────────────────

frontend-install:
	cd platform/frontend && npm install

frontend-run:
	cd platform/frontend && npm run dev

# ─── Examples ────────────────────────────────────────────────────────────

example-langchain:
	python examples/langchain_example.py

example-openai:
	python examples/openai_example.py
