import { useState } from 'react';
import type { Span } from '../types';
import { KindBadge } from './KindBadge';

function buildTree(spans: Span[]): Map<string | null, Span[]> {
  const map = new Map<string | null, Span[]>();
  for (const span of spans) {
    const parent = span.parent_span_id || null;
    if (!map.has(parent)) map.set(parent, []);
    map.get(parent)!.push(span);
  }
  return map;
}

function SpanRow({ span, depth, tree }: { span: Span; depth: number; tree: Map<string | null, Span[]> }) {
  const [expanded, setExpanded] = useState(false);
  const children = tree.get(span.span_id) || [];

  return (
    <div>
      <div
        className="flex items-center gap-2 py-1.5 px-2 hover:bg-gray-50 cursor-pointer border-b border-gray-100"
        style={{ paddingLeft: `${depth * 20 + 8}px` }}
        onClick={() => setExpanded(!expanded)}
      >
        <KindBadge kind={span.kind} />
        <span className="font-medium text-sm flex-1 truncate">{span.name}</span>
        <span className="text-xs text-gray-500">{span.duration_ms.toFixed(0)}ms</span>
        <span className={`text-xs ${span.status === 'error' ? 'text-red-600' : 'text-gray-400'}`}>
          {span.status}
        </span>
      </div>

      {expanded && (
        <div className="bg-gray-50 border-b border-gray-200 py-2 px-4" style={{ paddingLeft: `${depth * 20 + 28}px` }}>
          <SpanAttributes attributes={span.attributes} />
        </div>
      )}

      {children.map((child) => (
        <SpanRow key={child.span_id} span={child} depth={depth + 1} tree={tree} />
      ))}
    </div>
  );
}

function SpanAttributes({ attributes }: { attributes: Record<string, unknown> }) {
  const messages = extractMessages(attributes);
  const otherAttrs = Object.entries(attributes).filter(
    ([k]) => !k.startsWith('llm.input_messages') && !k.startsWith('llm.output_messages')
  );

  return (
    <div className="text-xs space-y-2">
      {messages.length > 0 && (
        <div>
          <div className="font-semibold text-gray-600 mb-1">Messages</div>
          {messages.map((msg, i) => (
            <div key={i} className="flex gap-2 mb-1">
              <span className="font-medium text-gray-500 w-16 shrink-0">{msg.role}</span>
              <span className="text-gray-800 whitespace-pre-wrap">{msg.content}</span>
            </div>
          ))}
        </div>
      )}
      {otherAttrs.length > 0 && (
        <div>
          <div className="font-semibold text-gray-600 mb-1">Attributes</div>
          <table className="w-full">
            <tbody>
              {otherAttrs.map(([k, v]) => (
                <tr key={k} className="border-b border-gray-100">
                  <td className="py-0.5 pr-4 text-gray-500 font-mono">{k}</td>
                  <td className="py-0.5 text-gray-800">{String(v)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function extractMessages(attrs: Record<string, unknown>): { role: string; content: string }[] {
  const messages: { role: string; content: string }[] = [];
  const keys = Object.keys(attrs).sort();

  // Find all message indices
  const indices = new Set<string>();
  for (const key of keys) {
    const match = key.match(/^llm\.(input|output)_messages\.(\d+)\.message\./);
    if (match) indices.add(`${match[1]}.${match[2]}`);
  }

  // First input messages, then output messages
  for (const prefix of ['input', 'output']) {
    let i = 0;
    while (true) {
      const roleKey = `llm.${prefix}_messages.${i}.message.role`;
      const contentKey = `llm.${prefix}_messages.${i}.message.content`;
      if (!(roleKey in attrs) && !(contentKey in attrs)) break;
      messages.push({
        role: String(attrs[roleKey] || prefix),
        content: String(attrs[contentKey] || ''),
      });
      i++;
    }
  }

  return messages;
}

export function SpanTree({ spans }: { spans: Span[] }) {
  const tree = buildTree(spans);
  const roots = tree.get(null) || [];

  if (spans.length === 0) {
    return <p className="text-gray-500 text-sm p-4">No spans.</p>;
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      {roots.map((span) => (
        <SpanRow key={span.span_id} span={span} depth={0} tree={tree} />
      ))}
    </div>
  );
}
