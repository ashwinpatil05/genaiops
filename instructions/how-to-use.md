# How to Use This Repo with Claude Code (or other coding agents)

This repo has a working SDK + HITL platform (v0 + v0.1 complete). Use this guide to onboard a coding agent for continued development.

## Orientation

```bash
# Start Claude Code in the project root
cd ~/genaiops
claude
```

Claude Code reads `CLAUDE.md` on session start. That file has the architectural mental model, tech stack, repo layout, and rules.

## First prompt for a new session

> Read `CLAUDE.md`, `specs/v0.1-scope.md`, and `specs/v0.1-roadmap.md`. Summarize what's been built, the architectural principles, and what's next. Then ask any clarifying questions.

## Key specs to read before making changes

| Area | Read first |
|------|-----------|
| SDK changes | `specs/sdk-design.md`, `specs/v0-scope.md` |
| Backend changes | `specs/backend-design.md`, `specs/data-model.md`, `specs/api-contract.md` |
| Frontend changes | `specs/ui.md`, `specs/v0.1-scope.md` |
| OTLP/ingestion | `specs/otlp-ingestion.md`, `specs/backend-design.md` |
| Citations | `docs/citation-contract.md`, `specs/v0.1-scope.md` |
| Export | `specs/export-schema.md` |
| Dependencies | `specs/dependencies.md` |
| Examples | `examples/healthcare_adk/README.md` |

## Running the project

```bash
make venv                    # create .venv with uv + Python 3.12
make sdk-install backend-install frontend-install
make up                      # Postgres + Phoenix in Docker
make backend-migrate         # apply Alembic migrations
make backend-up              # backend on :8000
make frontend-up             # frontend on :5173
```

## What's been built

### v0 (complete)
- SDK: `instrument()` one-liner, OpenInference instrumentors, multi-destination OTLP export
- Backend: OTLP receiver, Postgres storage, review API, annotation workflow, export CLI
- Frontend: queue page, trace detail with span tree, annotation form
- Examples: LangChain, OpenAI

### v0.1 (complete)
- Business user review UI: formatted responses (markdown), citations, simple feedback form
- Config-driven UI: `config.json` controls branding, features, labels
- Feedback Dashboard: developer view with stats, filters, expandable rows
- Citation contract: OTel-native extraction from retrieval spans, tool spans, trace metadata
- Content unwrapping: LangChain JSON + Google ADK JSON → plain text
- Queue filtering: excludes empty sub-agent traces from multi-agent frameworks
- Healthcare ADK example: 6-agent system with tools, RAG, DB, dual OTLP export

## The one anti-pattern to never introduce

**Do not manually construct OTel spans in code.** If you see code like `{"span_id": uuid.uuid4().hex, "kind": "llm", ...}` in any file under `sdk/` or `examples/`, it's wrong. OpenInference instrumentors produce spans. The SDK wires them up. We do not handcraft spans.

## Adding a new example

1. Create a directory under `examples/`
2. Add a `requirements.txt` with dependencies
3. Use OTel `TracerProvider` with `Resource({"service.name": "your-app"})` for proper app naming
4. Add dual OTLP exporters (Phoenix + HITL with `Authorization: Bearer dev-key` header)
5. Instrument with the appropriate OpenInference instrumentor
6. Add a `README.md` with architecture and setup instructions
7. Add a Makefile target if appropriate

See `examples/healthcare_adk/` for a complete reference.

## Adding a new frontend feature

1. Read `specs/ui.md` and `specs/v0.1-scope.md`
2. Check if `config.json` needs a new feature toggle
3. Use `useConfig()` hook for config access
4. Use `unwrapLangChainJson()` from `formatContent.ts` when displaying user_query or final_response
5. Use TanStack Query hooks from `api/hooks.ts` for data fetching
6. Tailwind only, no component libraries

## Adding a new backend endpoint

1. Read `specs/api-contract.md`
2. Add route in `platform/backend/app/routes/`
3. Register router in `app/main.py`
4. All `/v1/*` endpoints require `verify_token` dependency
5. Add to `specs/api-contract.md`
