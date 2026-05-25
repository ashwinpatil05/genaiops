# Dependencies

Pin to current stable. Don't add without asking.

## SDK (`sdk/pyproject.toml`)

### Core
```
opentelemetry-sdk >= 1.27
opentelemetry-exporter-otlp-proto-http >= 1.27
opentelemetry-api >= 1.27
pydantic >= 2.9
pydantic-settings >= 2.6
```

### Optional (extras per framework)
```toml
[project.optional-dependencies]
langchain = ["openinference-instrumentation-langchain"]
openai    = ["openinference-instrumentation-openai"]
anthropic = ["openinference-instrumentation-anthropic"]
dev = [
  "pytest >= 8.3",
  "pytest-asyncio >= 0.24",
  "ruff >= 0.7",
  "mypy >= 1.13",
]
```

Install: `pip install -e ".[langchain,openai,dev]"`

## Backend (`platform/backend/pyproject.toml`)

### Runtime
```
fastapi >= 0.115
uvicorn[standard] >= 0.32
sqlalchemy[asyncio] >= 2.0
asyncpg >= 0.30
alembic >= 1.13
pydantic >= 2.9
pydantic-settings >= 2.6
opentelemetry-proto >= 1.27       # for parsing OTLP protobuf in the receiver
```

### Dev
```
pytest >= 8.3
pytest-asyncio >= 0.24
httpx >= 0.28
opentelemetry-sdk >= 1.27          # to construct test OTLP payloads
ruff >= 0.7
mypy >= 1.13
```

## Frontend (`platform/frontend/package.json`)

### Runtime
```json
{
  "react": "^18.3",
  "react-dom": "^18.3",
  "react-router-dom": "^6.27",
  "@tanstack/react-query": "^5.59"
}
```

### Dev
```json
{
  "typescript": "^5.6",
  "vite": "^5.4",
  "@vitejs/plugin-react": "^4.3",
  "tailwindcss": "^3.4",
  "postcss": "^8.4",
  "autoprefixer": "^10.4",
  "@types/react": "^18.3",
  "@types/react-dom": "^18.3"
}
```

## Deliberately not used

### SDK
- `opentelemetry-instrumentation` (the OTel community auto-instrumentations) — we use OpenInference's specifically, not generic OTel
- `grpcio` — HTTP only in v0
- Custom span builders — never

### Backend
- `httpx` for sync client (we use async everywhere)
- Celery / RQ — no background jobs
- Redis — Postgres is enough
- Sentry / structlog — stdlib logging fine for v0

### Frontend
- Redux / Zustand — TanStack Query + useState suffice
- shadcn/ui / MUI / Chakra — Tailwind primitives enough
- Storybook — single user, ~12 components
- Vitest / RTL — no frontend tests in v0
- date-fns / dayjs — native Date is enough
- axios / ky — native fetch wrapped in 20 lines

If any of these turns out to be needed: it's a v1 conversation.
