# Reviewer UI

React 18 + TypeScript + Vite + Tailwind. TanStack Query for server state. React Router for navigation.

**Audience:** Two tiers:
- **Business users** — review agent output, give feedback. See formatted responses and citations, never raw JSON.
- **Developers** — see feedback patterns on the Feedback Dashboard. Can optionally enable span tree view via config.

## Config-Driven UI

All branding, feature toggles, and labels are controlled by `platform/frontend/public/config.json`:

```json
{
  "branding": {
    "appName": "AI Review Portal",
    "logo": null,
    "primaryColor": "#2563eb"
  },
  "features": {
    "showCitations": true,
    "citationSources": ["retrieval", "tool", "metadata"],
    "showSpanTree": false,
    "markdownResponse": true,
    "feedbackDashboard": true
  },
  "labels": {
    "verdictUp": "Helpful",
    "verdictDown": "Not helpful",
    "verdictNeutral": "Unsure",
    "queueTitle": "Review Queue",
    "feedbackTitle": "Feedback Dashboard"
  }
}
```

Config is loaded once at startup via `useConfig()` hook and provided via React Context.

## Pages

### `/` — redirects to `/queue`

### `/queue` — Review Queue

List of unannotated traces with meaningful content (empty sub-agent traces are filtered out by the backend).

- Each card shows: timestamp, app name, user query (unwrapped from framework JSON), response preview
- App filter input
- Count badge in nav bar
- Cards link to `/trace/:traceId`

Content unwrapping: `formatContent.ts` handles LangChain JSON (`{"lc": 1, ...}`) and Google ADK JSON (`{"content": {"parts": [{"text": "..."}]}}`) — extracts clean text for display.

### `/trace/:traceId` — Trace Detail (business user view)

Clean, non-technical layout:

**1. User Query card** — the original question, well-formatted

**2. Agent Response** — rendered as markdown via `ResponseRenderer` (uses `react-markdown` + `remark-gfm`). LangChain and ADK JSON are unwrapped to plain text before rendering.

**3. Citations section** — extracted from OTel spans in priority order:
1. Retrieval spans (`retrieval.documents.N.document.*`)
2. Tool spans (`tool.name` + `output.value`)
3. Trace metadata (`metadata.citations[]`)

If no citations found, shows LLM input messages as context (extracted from `llm.input_messages.N.message.*` attributes).

Each citation rendered as an expandable `CitationCard` with numbered badge, title, content, and source.

Controlled by `config.features.showCitations` and `config.features.citationSources`.

**4. Feedback Form** — large thumbs up/down/neutral buttons with emoji icons and config-driven labels, dimension inputs with human-readable labels, optional comment textarea.

**5. "Review Next" button** — appears after feedback submission, loads next trace via `/v1/queue/next`.

**6. Span tree** (optional) — only visible when `config.features.showSpanTree` is true. Indented list, hierarchical by `parent_span_id`, with OpenInference-aware display blocks:
- Messages block (LLM spans): chat-style view of input/output messages
- Documents block (RETRIEVER spans): list with score and snippet
- Token counts (LLM): formatted if present
- Tool I/O (TOOL): input/output as `<pre>`
- Fallback: flat key-value list under "Attributes"

### `/feedback` — Feedback Dashboard (developer view)

Only visible when `config.features.feedbackDashboard` is true.

**Stats bar:** total annotated, thumbs up count, thumbs down count, neutral count, dimension averages.

**Filter bar:** by app, by verdict.

**Table/list:** timestamp, query preview (unwrapped), verdict icon, comment snippet. Click to expand full detail (response + all dimension scores).

**Pagination:** offset-based, "Load more" button.

## Components

### Layout & Navigation
- `<App />` — router, ConfigProvider wrapper
- `<NavBar />` — app name from config, links to Queue + Feedback, unannotated count badge

### Queue
- `<QueuePage />` — fetches queue, renders cards with unwrapped content

### Trace Detail
- `<TraceDetailPage />` — business-user layout: query → response → citations → feedback
- `<ResponseRenderer />` — markdown rendering via react-markdown, unwraps LangChain/ADK JSON first
- `<CitationCard />` / `<CitationList />` — expandable cards with numbered badges
- `<FeedbackForm />` — thumbs up/down/neutral with config labels, dimensions, comment

### Feedback Dashboard
- `<FeedbackDashboard />` — stats, filters, expandable annotation list

### Span Tree (developer mode)
- `<SpanTree />` — recursive hierarchical view
- `<SpanRow />` — handles known OpenInference blocks
- `<MessagesBlock />` — chat-style for LLM messages
- `<DocumentsBlock />` — retrieval documents
- `<AttributesTable />` — fallback flat KV view

### Shared
- `<StatusBadge />`, `<KindBadge />`

## Key Libraries

### Content Extraction (`src/lib/`)
- `formatContent.ts` — `unwrapLangChainJson()`: detects and extracts plain text from LangChain serialized JSON (`{"lc": 1, ...}`) and Google ADK event JSON (`{"content": {"parts": [{"text": "..."}]}}`)
- `extractCitations.ts` — extracts citations from 3 OTel-native sources (retrieval → tool → metadata), configurable via `citationSources`
- `extractLlmContext.ts` — extracts LLM input messages from span attributes as fallback context when no citations found

### Config
- `hooks/useConfig.ts` — `useConfigQuery()` fetches `config.json` with staleTime: Infinity; `ConfigContext` + `useConfig()` for component access

### API Client
- `src/api/client.ts` — typed fetch wrapper
- `src/api/hooks.ts` — TanStack Query hooks: `useQueue`, `useTrace`, `useAnnotations`, `useSubmitAnnotation`, `useTaxonomy`, `useFeedback`, `useFeedbackStats`
- `src/types.ts` — TypeScript types including `AppConfig`, `Span`, `Trace`, etc.

## Styling

Tailwind only. No component library.
- System fonts
- `max-w-4xl mx-auto px-6` on content
- Cards: `border rounded-lg p-4 hover:bg-gray-50`
- Status badges: small colored pills
- Span kind badges: colored (LLM blue, TOOL purple, RETRIEVAL green, AGENT orange)
- Span tree indent: `pl-{depth*4}`
- No dark mode, no animations
- `@tailwindcss/typography` for prose styling on markdown responses

## Vite config

Proxy `/v1/*` and `/health` to `http://localhost:8000`.

## Frontend testing

None in v0/v0.1. Backend has tests. UI evolves rapidly; tests would slow that down.

## Empty states

- Empty queue: helpful message + curl example for ingesting a test trace
- Trace not found: 404 with link back to `/queue`
- API error: error banner + retry
- No citations: shows LLM input messages as context, or nothing if those are also absent
