# How to Use This Plan with Claude Code

This directory is a build plan, not a codebase yet. Hand it to Claude Code; Claude Code executes the v0 build, one milestone at a time.

## Setup (do once)

```bash
# 1. Create a fresh project directory
mkdir ~/genaiops && cd ~/genaiops
git init

# 2. Copy this plan into the project root
cp -r /path/to/this/* .

# 3. Start Claude Code
claude
```

Claude Code reads `CLAUDE.md` on session start.

## First prompt

Don't ask Claude Code to start Milestone 1 immediately. First, get it to confirm it understands:

> Read `CLAUDE.md`, `specs/v0-scope.md`, and `specs/v0-roadmap.md`. Summarize back to me: what we're building, the architectural principle (no manual span construction — OpenInference does that), and the nine milestones. Then ask any clarifying questions before we start.

If the summary is right, then:

> Start Milestone 1.

For each subsequent milestone, hand off explicitly:

> Milestone 1 is committed. Move to Milestone 2. Read `specs/sdk-design.md` first.

## Skills

You don't need to install any skills for this project. The specs are detailed enough that Claude Code will do well from them alone.

If you have team skills for any of the following, install them — but treat as accelerators, not requirements:
- FastAPI conventions
- SQLAlchemy 2 async patterns
- pytest conventions
- React + TypeScript + Vite patterns
- TanStack Query patterns
- Tailwind conventions

If your skills directory is empty, skip this. Don't pre-install generic skills that may misalign with the specs.

## What to do when Claude Code suggests scope expansion

It will happen. The model has been trained on full systems and will sometimes propose adding a Collector, a background worker, more frameworks, more endpoints. When it does:

- Reference `specs/v0-scope.md` and say what's out of scope
- Or, if the suggestion is genuinely good, capture it as a v1 candidate and continue

The one anti-pattern to watch for specifically — and the reason this whole project was rebuilt — is **manually constructing OTel spans in code**. If you ever see code like `{"span_id": uuid.uuid4().hex, "kind": "llm", ...}` in any file under `sdk/` or `examples/`, it's wrong. OpenInference instrumentors produce spans. The SDK wires them up. We do not handcraft spans.

## Definition of done

Per `CLAUDE.md`: a nine-step end-to-end test where the same trace flows from one `instrument()` call to both Phoenix and HITL, you annotate it in HITL, and export it to JSONL.

When that works, v0 is done.

## After v0

Use it for at least a week with your own agents. Then decide v1 from observed pain.
