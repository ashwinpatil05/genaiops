import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQueue } from '../api/hooks';
import { useConfig } from '../hooks/useConfig';
import { unwrapLangChainJson } from '../lib/formatContent';

export function QueuePage() {
  const config = useConfig();
  const [app, setApp] = useState<string>('');
  const { data, isLoading, error, refetch } = useQueue(app || undefined);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">{config.labels.queueTitle}</h1>
          {data && (
            <p className="text-sm text-gray-500 mt-0.5">
              {data.total_unannotated} item{data.total_unannotated !== 1 ? 's' : ''} to review
            </p>
          )}
        </div>
        <div className="flex items-center gap-3">
          <input
            type="text"
            placeholder="Filter by app..."
            className="border rounded-lg px-3 py-1.5 text-sm w-48 focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
            value={app}
            onChange={(e) => setApp(e.target.value)}
          />
          <button
            onClick={() => refetch()}
            className="px-3 py-1.5 text-sm border rounded-lg hover:bg-gray-50 transition-colors"
          >
            Refresh
          </button>
        </div>
      </div>

      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="animate-pulse border rounded-xl p-5">
              <div className="h-3 bg-gray-200 rounded w-32 mb-3" />
              <div className="h-4 bg-gray-200 rounded w-3/4 mb-2" />
              <div className="h-4 bg-gray-200 rounded w-1/2" />
            </div>
          ))}
        </div>
      )}

      {error && <p className="text-red-600 text-sm">Error: {error.message}</p>}

      {data && data.items.length === 0 && (
        <div className="border rounded-xl p-12 text-center">
          <p className="text-gray-500 text-lg mb-1">All caught up!</p>
          <p className="text-gray-400 text-sm">No items in the review queue right now.</p>
        </div>
      )}

      {data && data.items.length > 0 && (
        <div className="space-y-3">
          {data.items.map((item) => {
            const query = item.user_query ? unwrapLangChainJson(item.user_query) : null;
            const response = item.final_response ? unwrapLangChainJson(item.final_response) : null;

            return (
              <Link
                key={item.trace_id}
                to={`/trace/${item.trace_id}`}
                className="block border rounded-xl p-5 bg-white hover:border-blue-300 hover:shadow-sm transition-all"
              >
                <div className="flex items-center gap-2 text-xs text-gray-400 mb-2">
                  <span>{new Date(item.started_at).toLocaleString()}</span>
                  {item.app_name && (
                    <>
                      <span>·</span>
                      <span className="font-medium text-gray-500">{item.app_name}</span>
                    </>
                  )}
                  {item.status === 'error' && (
                    <span className="px-1.5 py-0.5 bg-red-100 text-red-700 rounded text-xs font-medium">
                      Error
                    </span>
                  )}
                </div>
                {query && (
                  <p className="text-sm text-gray-900 font-medium mb-1 line-clamp-2">
                    {query}
                  </p>
                )}
                {response && (
                  <p className="text-sm text-gray-500 line-clamp-2">
                    {response}
                  </p>
                )}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
