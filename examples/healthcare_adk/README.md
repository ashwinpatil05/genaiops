# Healthcare Multi-Agent System (Google ADK + OpenAI)

A robust healthcare agent built with Google's Agent Development Kit (ADK) using OpenAI models via LiteLLM. Demonstrates multi-agent orchestration, RAG, tool calling, and database integration — all instrumented with OpenInference for observability.

## Architecture

```
                    ┌─────────────────────┐
                    │   Triage Agent       │  ← Root orchestrator
                    │   (routes queries)   │
                    └──────────┬──────────┘
                               │
            ┌──────────────────┼──────────────────┐
            │                  │                   │
   ┌────────▼────────┐ ┌──────▼───────┐ ┌────────▼────────┐
   │ Medical Info     │ │ Patient      │ │ Appointment     │
   │ Agent            │ │ Records      │ │ Agent           │
   │ (RAG + tools)    │ │ Agent (DB)   │ │ (scheduling)    │
   └────────┬────────┘ └──────┬───────┘ └────────┬────────┘
            │                  │                   │
   ┌────────▼────────┐ ┌──────▼───────┐ ┌────────▼────────┐
   │ Drug Interaction │ │ Lab Results  │ │ Insurance       │
   │ Checker (tool)   │ │ Agent (DB)   │ │ Verifier (tool) │
   └─────────────────┘ └──────────────┘ └─────────────────┘
```

**8 agents total:**
1. **Triage Agent** — Root orchestrator, routes to the right specialist
2. **Medical Info Agent** — RAG over medical knowledge base (drug info, conditions, guidelines)
3. **Drug Interaction Checker** — Tool that checks drug-drug interactions
4. **Symptom Analyzer** — Parallel agent analyzing symptoms against conditions
5. **Patient Records Agent** — Queries patient data from PostgreSQL
6. **Lab Results Agent** — Retrieves and interprets lab results from PostgreSQL
7. **Appointment Agent** — Schedules/checks appointments
8. **Insurance Verifier** — Verifies insurance coverage for procedures

## Setup

```bash
# From repo root
cd examples/healthcare_adk

# Install dependencies
uv pip install -r requirements.txt -p ../../.venv

# Set up the database (requires Postgres from `make up`)
../../.venv/bin/python setup_db.py

# Set your OpenAI key
export OPENAI_API_KEY=sk-...

# Run the agent
../../.venv/bin/python run.py
```

## What it demonstrates

- **Multi-agent orchestration** — Triage agent delegates to specialists
- **RAG** — Medical Info agent searches a knowledge base
- **Tool calling** — Drug interactions, insurance verification
- **Database integration** — Patient records and lab results from PostgreSQL
- **OpenInference tracing** — All spans flow to Phoenix + HITL for review
- **Parallel execution** — Symptom analysis runs multiple checks concurrently

## Traces

After running, check:
- Phoenix: http://localhost:6006 — full trace with all agent spans
- HITL UI: http://localhost:5173 — review and annotate the agent's output
