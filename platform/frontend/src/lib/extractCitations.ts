import type { Span } from '../types';

export interface Citation {
  title: string;
  content: string;
  source?: string;
}

/**
 * Extracts citations from retrieval spans in a trace.
 * Looks for OpenInference retrieval document attributes:
 *   retrieval.documents.N.document.content
 *   retrieval.documents.N.document.metadata.title
 *   retrieval.documents.N.document.metadata.source
 */
export function extractCitations(spans: Span[]): Citation[] {
  const citations: Citation[] = [];

  for (const span of spans) {
    if (span.kind !== 'retrieval' && span.kind !== 'RETRIEVER') continue;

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
