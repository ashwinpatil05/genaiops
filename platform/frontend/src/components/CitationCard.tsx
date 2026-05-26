import { useState } from 'react';
import type { Citation } from '../lib/extractCitations';

interface Props {
  citations: Citation[];
}

export function CitationList({ citations }: Props) {
  if (citations.length === 0) return null;

  return (
    <div className="space-y-2">
      <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wide">
        Sources ({citations.length})
      </h3>
      {citations.map((citation, i) => (
        <CitationCard key={i} citation={citation} index={i} />
      ))}
    </div>
  );
}

function CitationCard({ citation, index }: { citation: Citation; index: number }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border rounded-lg bg-white overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-2.5 flex items-center justify-between text-left hover:bg-gray-50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <span className="flex-shrink-0 w-5 h-5 rounded-full bg-blue-100 text-blue-700 text-xs flex items-center justify-center font-medium">
            {index + 1}
          </span>
          <span className="text-sm font-medium text-gray-800 truncate">
            {citation.title}
          </span>
        </div>
        <span className="text-gray-400 text-xs">{expanded ? '▲' : '▼'}</span>
      </button>
      {expanded && (
        <div className="px-4 pb-3 border-t">
          <p className="text-sm text-gray-700 whitespace-pre-wrap mt-2">
            {citation.content}
          </p>
          {citation.source && (
            <p className="text-xs text-gray-400 mt-2">Source: {citation.source}</p>
          )}
        </div>
      )}
    </div>
  );
}
