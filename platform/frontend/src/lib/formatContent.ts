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

/** Extract text from Google ADK event JSON structures. */
function extractAdkText(record: Record<string, unknown>): string | null {
  // ADK output: {content: {parts: [{text: "..."}]}, model_version: "...", ...}
  // ADK input:  {new_message: {parts: [{text: "..."}]}, user_id: "...", ...}
  const candidates = [record.content, record.new_message];
  for (const candidate of candidates) {
    const text = extractPartsText(candidate);
    if (text) return text;
  }
  // ADK top-level parts: {parts: [{text: "..."}]}
  const topText = extractPartsText(record);
  if (topText) return topText;
  return null;
}

function extractPartsText(obj: unknown): string | null {
  if (!obj || typeof obj !== 'object') return null;
  const rec = obj as Record<string, unknown>;
  if (!Array.isArray(rec.parts)) return null;
  const texts: string[] = [];
  for (const part of rec.parts) {
    if (part && typeof part === 'object') {
      const p = part as Record<string, unknown>;
      if (typeof p.text === 'string' && p.text) texts.push(p.text);
    }
  }
  return texts.length > 0 ? texts.join('\n\n') : null;
}

function extractTextFromParsed(obj: unknown): string {
  if (typeof obj === 'string') return obj;
  if (!obj || typeof obj !== 'object') return String(obj ?? '');

  const record = obj as Record<string, unknown>;

  // Google ADK event: {content: {parts: [{text: "..."}]}, ...} or {new_message: {parts: [{text: "..."}]}}
  const adkText = extractAdkText(record);
  if (adkText) return adkText;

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
