import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQueue } from '../api/hooks';
import { StatusBadge } from '../components/StatusBadge';

export function QueuePage() {
  const [app, setApp] = useState<string>('');
  const { data, isLoading, error, refetch } = useQueue(app || undefined);

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-xl font-semibold">Review Queue</h1>
        <div className="flex items-center gap-3">
          <input
            type="text"
            placeholder="Filter by app..."
            className="border rounded px-2 py-1 text-sm w-48"
            value={app}
            onChange={(e) => setApp(e.target.value)}
          />
          <button
            onClick={() => refetch()}
            className="px-3 py-1 text-sm border rounded hover:bg-gray-50"
          >
            Refresh
          </button>
        </div>
      </div>

      {isLoading && <p className="text-gray-500">Loading...</p>}
      {error && <p className="text-red-600 text-sm">Error: {error.message}</p>}

      {data && (
        <>
          <p className="text-sm text-gray-500 mb-4">
            {data.total_unannotated} unannotated trace{data.total_unannotated !== 1 ? 's' : ''}
          </p>

          {data.items.length === 0 ? (
            <div className="border rounded-lg p-8 text-center text-gray-500">
              <p className="mb-2">Queue is empty.</p>
              <p className="text-xs">Run your agent with the SDK to send traces here.</p>
            </div>
          ) : (
            <div className="space-y-2">
              {data.items.map((item) => (
                <Link
                  key={item.trace_id}
                  to={`/trace/${item.trace_id}`}
                  className="block border rounded-lg p-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-center gap-2 text-sm text-gray-500 mb-1">
                    <span>{new Date(item.started_at).toLocaleString()}</span>
                    <span>·</span>
                    <span className="font-medium text-gray-700">{item.app_name || '—'}</span>
                    <span>·</span>
                    <StatusBadge status={item.status} />
                  </div>
                  {item.user_query && (
                    <p className="text-sm text-gray-800 truncate">
                      <span className="font-medium">Q:</span> {item.user_query}
                    </p>
                  )}
                  {item.final_response && (
                    <p className="text-sm text-gray-600 truncate">
                      <span className="font-medium">A:</span> {item.final_response}
                    </p>
                  )}
                </Link>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
