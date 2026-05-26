/**
 * Detects and unwraps LangChain serialized JSON to extract plain text content.
 * LangChain wraps messages in {"lc": 1, "type": "constructor", "kwargs": {"content": "..."}}
 */

export function unwrapLangChainJson(raw: string): string {
  if (!raw || !raw.trim().startsWith('{')) return raw;

  try {
    const parsed = JSON.parse(raw);
    return extractTextFromParsed(parsed);
  } catch {
    return raw;
  }
}

function extractTextFromParsed(obj: unknown): string {
  if (typeof obj === 'string') return obj;
  if (!obj || typeof obj !== 'object') return String(obj ?? '');

  const record = obj as Record<string, unknown>;

  // LangChain message: {kwargs: {content: "..."}}
  if (record.kwargs && typeof record.kwargs === 'object') {
    const kwargs = record.kwargs as Record<string, unknown>;
    if (typeof kwargs.content === 'string') return kwargs.content;
  }

  // LangChain LLMResult: {generations: [[{text: "..."}]]}
  if (Array.isArray(record.generations)) {
    const generations = record.generations as unknown[][];
    const texts: string[] = [];
    for (const gen of generations) {
      if (Array.isArray(gen)) {
        for (const g of gen) {
          if (g && typeof g === 'object') {
            const item = g as Record<string, unknown>;
            if (typeof item.text === 'string' && item.text) {
              texts.push(item.text);
            } else if (item.message && typeof item.message === 'object') {
              const msg = item.message as Record<string, unknown>;
              if (msg.kwargs && typeof msg.kwargs === 'object') {
                const kwargs = msg.kwargs as Record<string, unknown>;
                if (typeof kwargs.content === 'string' && kwargs.content) {
                  texts.push(kwargs.content);
                }
              }
            }
          }
        }
      }
    }
    if (texts.length > 0) return texts.join('\n\n');
  }

  // LangChain messages list: {messages: [[{kwargs: {content: "..."}}]]}
  if (Array.isArray(record.messages)) {
    const messages = record.messages.flat() as unknown[];
    const texts: string[] = [];
    for (const msg of messages) {
      if (msg && typeof msg === 'object') {
        const m = msg as Record<string, unknown>;
        if (m.kwargs && typeof m.kwargs === 'object') {
          const kwargs = m.kwargs as Record<string, unknown>;
          if (typeof kwargs.content === 'string') {
            texts.push(kwargs.content);
          }
        }
      }
    }
    if (texts.length > 0) return texts.join('\n\n');
  }

  // Fallback: return raw
  return JSON.stringify(obj, null, 2);
}
