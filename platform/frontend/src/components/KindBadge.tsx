const colors: Record<string, string> = {
  llm: 'bg-blue-100 text-blue-800',
  tool: 'bg-purple-100 text-purple-800',
  retrieval: 'bg-green-100 text-green-800',
  sub_agent: 'bg-orange-100 text-orange-800',
  chain: 'bg-gray-100 text-gray-700',
  embedding: 'bg-teal-100 text-teal-800',
  rerank: 'bg-indigo-100 text-indigo-800',
};

export function KindBadge({ kind }: { kind: string }) {
  const cls = colors[kind] || 'bg-gray-50 text-gray-600';
  return (
    <span className={`inline-flex px-2 py-0.5 text-xs font-medium rounded uppercase ${cls}`}>
      {kind}
    </span>
  );
}
