import type { Span } from '../types';

export interface LlmMessage {
  role: string;
  content: string;
}

/**
 * Extracts LLM input messages from spans to show as context.
 * Used when no citations (retrieval/tool/metadata) are available.
 *
 * Looks for OpenInference LLM span attributes:
 *   llm.input_messages.N.message.role
 *   llm.input_messages.N.message.content
 */
export function extractLlmContext(spans: Span[]): LlmMessage[] {
  for (const span of spans) {
    const kind = String(span.kind).toLowerCase();
    if (kind !== 'llm') continue;

    const messages = extractMessages(span.attributes);
    if (messages.length > 0) return messages;
  }

  return [];
}

function extractMessages(attrs: Record<string, unknown>): LlmMessage[] {
  const messages: LlmMessage[] = [];
  let i = 0;

  while (true) {
    const roleKey = `llm.input_messages.${i}.message.role`;
    const contentKey = `llm.input_messages.${i}.message.content`;

    const role = attrs[roleKey];
    const content = attrs[contentKey];

    if (role === undefined && content === undefined) break;

    if (content) {
      messages.push({
        role: String(role ?? 'user'),
        content: String(content),
      });
    }
    i++;
  }

  return messages;
}
