# Reviewer UI

React 18 + TypeScript + Vite + Tailwind. TanStack Query for server state. React Router for navigation.

**Audience:** you, evaluating your own agents. One user, no auth UX, minimum polish.

## Pages

### `/` — redirects to `/queue`

### `/queue` — list of unannotated traces

```
┌─────────────────────────────────────────────────────────────┐
│ HITL Review                       [refresh]   [app: all ▾]  │
├─────────────────────────────────────────────────────────────┤
│ 12 unannotated traces                                       │
│                                                             │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ 2026-05-24 10:00  ·  finance-research  ·  [success]    │ │
│ │ Q: What was Q3 revenue?                                 │ │
│ │ A: Q3 revenue was $1.24B.                               │ │
│ └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

Each card links to `/trace/:trace_id`. App filter dropdown (built from distinct `app_name` values returned by the queue endpoint). Limit 50, no pagination.

### `/trace/:traceId` — detail + annotation

Three sections, max-width ~900px:

**1. Trace header**

```
Trace: 0123456789abcdef…                                  [copy id]
success · Started 10:00:00 · Duration 4.0s · finance-research

▸ User query   (collapse if > 3 lines)
▸ Final response
▸ Metadata     (key/value table from trace.metadata)
```

**2. Span tree**

Indented list, hierarchical by `parent_span_id`. Each row:

```
[LLM]   ChatOpenAI                 2.1s   ok
[TOOL]  knowledge_base.search      0.4s   ok
[LLM]   ChatOpenAI (synthesis)     1.5s   ok   ◄ expanded
        ─────────────────────────────────────────────
        llm.model_name          gpt-4o-mini
        llm.token_count.prompt  1234
        ...
        Messages
          system  > You are a finance researcher.
          user    > Based on the query result...
          assistant > Q3 revenue was $1.24B.
```

Key UI logic: the SpanRow component renders attributes generically, but knows about a few **OpenInference-aware display blocks**:

- **Messages block** (for LLM spans): combines `llm.input_messages.N.*` and `llm.output_messages.N.*` into a chat-like view
- **Documents block** (for RETRIEVAL spans): renders `retrieval.documents.N.*` as a list with score and snippet
- **Token counts** (LLM): formatted nicely if `llm.token_count.prompt/completion/total` present
- **Tool I/O** (TOOL): `input.value` and `output.value` rendered as `<pre>`

Anything else: render as a flat key-value list under "Attributes".

Span kinds get colored badges (LLM blue, TOOL purple, RETRIEVAL green, AGENT orange, CHAIN gray, others light gray).

**3. Annotation form**

```
Verdict       ( ) thumbs up   ( ) thumbs down   ( ) neutral

Dimensions
  Factual accuracy      1  2  3  4  5
  Tool selection        [dropdown]
  Groundedness          [dropdown]

Comment       [textarea]

                                            [Submit]
```

Form pulls structure from `GET /v1/taxonomy` so adding a dimension to the backend automatically appears in the UI. Dimensions are optional (you can submit thumbs-up alone).

On success: invalidate the queue query, show "Saved — next trace?" link calling `/v1/queue/next`.

Below the form: prior annotations on this trace (if any) as read-only cards.

## Components

- `<App />` — router
- `<Layout />` — header bar
- `<QueuePage />`
- `<TraceCard />`
- `<TraceDetailPage />`
- `<TraceHeader />`
- `<SpanTree />` — recursive
- `<SpanRow />` — handles known OI blocks
- `<MessagesBlock />` — chat-style for LLM messages
- `<DocumentsBlock />` — retrieval documents
- `<AttributesTable />` — fallback flat KV view
- `<AnnotationForm />` — reads taxonomy from API
- `<PriorAnnotations />`
- `<StatusBadge />`, `<KindBadge />`

~12 small components.

## API client

`src/api/client.ts` — typed fetch wrapper.
`src/api/hooks.ts` — TanStack Query hooks: `useQueue`, `useTrace`, `useAnnotations`, `useSubmitAnnotation`, `useTaxonomy`.
`src/types/index.ts` — TypeScript types mirroring backend Pydantic schemas (manual sync, no codegen for v0).

## Styling

Tailwind only. No component library.
- System fonts
- `max-w-4xl mx-auto px-6` on content
- Cards: `border rounded-lg p-4 hover:bg-gray-50`
- Status badges: small colored pills
- Span tree indent: `pl-{depth*4}`
- No dark mode, no animations

## Vite config

Proxy `/v1/*` and `/health` to `http://localhost:8000`.

## Frontend testing

None in v0. Backend has tests. UI evolves; tests would slow that down.

## Empty states

- Empty queue: helpful message + curl example for ingesting a test trace
- Trace not found: 404 with link back to `/queue`
- API error: error banner + retry
