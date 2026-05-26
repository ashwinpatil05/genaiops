import type { Span, TraceDetail } from '../types';

export interface Citation {
  title: string;
  content: string;
  source?: string;
}

type CitationSource = 'retrieval' | 'tool' | 'metadata';

/**
 * Extracts citations from a trace using multiple sources in priority order.
 * All sources use standard OTel/OpenInference span attributes — no custom protocol.
 *
 * Sources (checked in order, configurable via config.features.citationSources):
 * 1. Retrieval spans — OpenInference RETRIEVER kind with retrieval.documents.*
 * 2. Tool spans — OpenInference TOOL kind with tool.name + output.value
 * 3. Trace metadata — metadata.citations[] array (escape hatch)
 */
export function extractCitations(
  trace: TraceDetail,
  enabledSources: CitationSource[] = ['retrieval', 'tool', 'metadata']
): Citation[] {
  const citations: Citation[] = [];

  if (enabledSources.includes('retrieval')) {
    citations.push(...extractFromRetrieval(trace.spans));
  }

  if (enabledSources.includes('tool') && citations.length === 0) {
    citations.push(...extractFromTools(trace.spans));
  }

  if (enabledSources.includes('metadata') && citations.length === 0) {
    citations.push(...extractFromMetadata(trace.metadata));
  }

  return citations;
}

/**
 * Source 1: Retrieval spans (RAG pipelines)
 *
 * Produced automatically by OpenInference instrumentors for:
 * - LangChain retrievers (langchain.retrievers.*)
 * - LlamaIndex query engines
 *
 * Attributes:
 *   retrieval.documents.N.document.content
 *   retrieval.documents.N.document.metadata.title
 *   retrieval.documents.N.document.metadata.source
 */
function extractFromRetrieval(spans: Span[]): Citation[] {
  const citations: Citation[] = [];

  for (const span of spans) {
    const kind = String(span.kind).toLowerCase();
    if (kind !== 'retrieval' && kind !== 'retriever') continue;

    const attrs = span.attributes;
    let i = 0;
    while (true) {
      const contentKey = `retrieval.documents.${i}.document.content`;
      const content = attrs[contentKey];
      if (content === undefined) break;

      const titleKey = `retrieval.documents.${i}.document.metadata.title`;
      const sourceKey = `retrieval.documents.${i}.document.metadata.source`;

      citations.push({
        title: String(attrs[titleKey] ?? `Document ${i + 1}`),
        content: String(content),
        source: attrs[sourceKey] != null ? String(attrs[sourceKey]) : undefined,
      });
      i++;
    }
  }

  return citations;
}

/**
 * Source 2: Tool spans (tool-calling agents)
 *
 * Produced automatically by OpenInference instrumentors when agents call tools.
 * Uses tool.name as citation title and output.value as content.
 *
 * Attributes:
 *   tool.name — name of the tool called
 *   output.value — the tool's output (used as citation content)
 */
function extractFromTools(spans: Span[]): Citation[] {
  const citations: Citation[] = [];

  for (const span of spans) {
    const kind = String(span.kind).toLowerCase();
    if (kind !== 'tool') continue;

    const attrs = span.attributes;
    const output = attrs['output.value'];
    if (!output) continue;

    const toolName = attrs['tool.name'] ?? span.name;

    citations.push({
      title: String(toolName),
      content: String(output),
    });
  }

  return citations;
}

/**
 * Source 3: Trace metadata (escape hatch)
 *
 * If the trace's metadata contains a `citations` array, use those directly.
 * This allows apps to pass explicit citations outside of OTel span attributes.
 *
 * Expected format:
 *   metadata.citations = [{ title: "...", content: "...", source: "..." }, ...]
 */
function extractFromMetadata(metadata: Record<string, unknown>): Citation[] {
  const raw = metadata?.citations;
  if (!Array.isArray(raw)) return [];

  const citations: Citation[] = [];
  for (const item of raw) {
    if (item && typeof item === 'object' && 'content' in item) {
      const obj = item as Record<string, unknown>;
      citations.push({
        title: String(obj.title ?? 'Source'),
        content: String(obj.content),
        source: obj.source != null ? String(obj.source) : undefined,
      });
    }
  }

  return citations;
}
