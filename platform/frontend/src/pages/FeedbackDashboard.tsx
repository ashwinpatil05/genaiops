import { useState } from 'react';
import { useConfig } from '../hooks/useConfig';
import { useFeedback, useFeedbackStats } from '../api/hooks';
import { unwrapLangChainJson } from '../lib/formatContent';

export function FeedbackDashboard() {
  const config = useConfig();
  const [app, setApp] = useState('');
  const [verdict, setVerdict] = useState('');
  const [offset, setOffset] = useState(0);
  const limit = 25;

  const { data: stats } = useFeedbackStats(app || undefined);
  const { data, isLoading } = useFeedback({
    app: app || undefined,
    verdict: verdict || undefined,
    offset,
    limit,
  });

  const verdictIcon = (v: string) => {
    switch (v) {
      case 'thumbs_up': return '👍';
      case 'thumbs_down': return '👎';
      default: return '🤷';
    }
  };

  return (
    <div>
      <h1 className="text-xl font-semibold text-gray-900 mb-4">{config.labels.feedbackTitle}</h1>

      {/* Stats bar */}
      {stats && (
        <div className="grid grid-cols-4 gap-4 mb-6">
          <StatCard label="Total Feedback" value={stats.total_annotated} />
          <StatCard label={config.labels.verdictUp} value={stats.thumbs_up} color="text-green-700" />
          <StatCard label={config.labels.verdictDown} value={stats.thumbs_down} color="text-red-700" />
          <StatCard label={config.labels.verdictNeutral} value={stats.neutral} color="text-gray-600" />
        </div>
      )}

      {/* Dimension averages */}
      {stats && Object.keys(stats.dimension_averages).length > 0 && (
        <div className="bg-white border rounded-xl p-4 mb-6">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">Average Scores</p>
          <div className="flex gap-6">
            {Object.entries(stats.dimension_averages).map(([key, avg]) => (
              <div key={key} className="text-center">
                <p className="text-lg font-semibold text-gray-900">{avg}</p>
                <p className="text-xs text-gray-500">{key.replace(/_/g, ' ')}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex gap-3 mb-4">
        <input
          type="text"
          placeholder="Filter by app..."
          value={app}
          onChange={(e) => { setApp(e.target.value); setOffset(0); }}
          className="border rounded-lg px-3 py-1.5 text-sm w-40 focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
        />
        <select
          value={verdict}
          onChange={(e) => { setVerdict(e.target.value); setOffset(0); }}
          className="border rounded-lg px-3 py-1.5 text-sm focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
        >
          <option value="">All verdicts</option>
          <option value="thumbs_up">{config.labels.verdictUp}</option>
          <option value="thumbs_down">{config.labels.verdictDown}</option>
          <option value="neutral">{config.labels.verdictNeutral}</option>
        </select>
        {data && (
          <span className="text-sm text-gray-500 self-center ml-auto">
            {data.total} result{data.total !== 1 ? 's' : ''}
          </span>
        )}
      </div>

      {/* Feedback list */}
      {isLoading && <p className="text-gray-500 text-sm">Loading...</p>}

      {data && data.items.length === 0 && (
        <div className="border rounded-xl p-12 text-center">
          <p className="text-gray-500">No feedback yet.</p>
        </div>
      )}

      {data && data.items.length > 0 && (
        <div className="space-y-2">
          {data.items.map((item, i) => (
            <FeedbackRow key={`${item.trace_id}-${i}`} item={item} verdictIcon={verdictIcon} />
          ))}
        </div>
      )}

      {/* Pagination */}
      {data && data.total > limit && (
        <div className="flex justify-center gap-3 mt-6">
          <button
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - limit))}
            className="px-3 py-1.5 text-sm border rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            ← Previous
          </button>
          <span className="text-sm text-gray-500 self-center">
            {offset + 1}–{Math.min(offset + limit, data.total)} of {data.total}
          </span>
          <button
            disabled={offset + limit >= data.total}
            onClick={() => setOffset(offset + limit)}
            className="px-3 py-1.5 text-sm border rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, color }: { label: string; value: number; color?: string }) {
  return (
    <div className="bg-white border rounded-xl p-4 text-center">
      <p className={`text-2xl font-bold ${color ?? 'text-gray-900'}`}>{value}</p>
      <p className="text-xs text-gray-500 mt-0.5">{label}</p>
    </div>
  );
}

function FeedbackRow({
  item,
  verdictIcon,
}: {
  item: { trace_id: string; app_name: string | null; user_query: string | null; final_response: string | null; started_at: string; verdict: string; dimensions: Record<string, unknown>; freeform_comment: string | null; reviewer_id: string; annotated_at: string };
  verdictIcon: (v: string) => string;
}) {
  const [expanded, setExpanded] = useState(false);
  const query = item.user_query ? unwrapLangChainJson(item.user_query) : null;
  const response = item.final_response ? unwrapLangChainJson(item.final_response) : null;

  return (
    <div className="border rounded-xl bg-white overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-5 py-3 flex items-center gap-3 text-left hover:bg-gray-50 transition-colors"
      >
        <span className="text-lg">{verdictIcon(item.verdict)}</span>
        <div className="flex-1 min-w-0">
          <p className="text-sm text-gray-900 truncate font-medium">
            {query ?? '—'}
          </p>
          <div className="flex gap-2 text-xs text-gray-400 mt-0.5">
            <span>{new Date(item.annotated_at).toLocaleString()}</span>
            {item.app_name && <span>· {item.app_name}</span>}
            <span>· {item.reviewer_id}</span>
          </div>
        </div>
        {item.freeform_comment && (
          <span className="text-xs text-gray-400 italic truncate max-w-48">
            "{item.freeform_comment}"
          </span>
        )}
        <span className="text-gray-400 text-xs flex-shrink-0">{expanded ? '▲' : '▼'}</span>
      </button>

      {expanded && (
        <div className="px-5 pb-4 border-t space-y-3 pt-3">
          {query && (
            <div>
              <p className="text-xs font-medium text-gray-400 uppercase">Question</p>
              <p className="text-sm text-gray-800 mt-0.5">{query}</p>
            </div>
          )}
          {response && (
            <div>
              <p className="text-xs font-medium text-gray-400 uppercase">Response</p>
              <p className="text-sm text-gray-700 mt-0.5 whitespace-pre-wrap">{response}</p>
            </div>
          )}
          {Object.keys(item.dimensions).length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-400 uppercase">Dimensions</p>
              <div className="flex gap-4 mt-0.5">
                {Object.entries(item.dimensions).map(([k, v]) => (
                  <span key={k} className="text-sm text-gray-600">
                    {k.replace(/_/g, ' ')}: <strong>{String(v)}</strong>
                  </span>
                ))}
              </div>
            </div>
          )}
          {item.freeform_comment && (
            <div>
              <p className="text-xs font-medium text-gray-400 uppercase">Comment</p>
              <p className="text-sm text-gray-700 italic mt-0.5">"{item.freeform_comment}"</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
