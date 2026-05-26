import { useState } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { useTrace } from '../api/hooks';
import { useConfig } from '../hooks/useConfig';
import { ResponseRenderer } from '../components/ResponseRenderer';
import { CitationList } from '../components/CitationCard';
import { FeedbackForm } from '../components/FeedbackForm';
import { SpanTree } from '../components/SpanTree';
import { extractCitations } from '../lib/extractCitations';
import { extractLlmContext } from '../lib/extractLlmContext';
import { unwrapLangChainJson } from '../lib/formatContent';

export function TraceDetailPage() {
  const { traceId } = useParams<{ traceId: string }>();
  const { data: trace, isLoading, error } = useTrace(traceId!);
  const config = useConfig();
  const navigate = useNavigate();
  const [feedbackDone, setFeedbackDone] = useState(false);

  if (isLoading) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-4 bg-gray-200 rounded w-24" />
        <div className="h-20 bg-gray-200 rounded" />
        <div className="h-40 bg-gray-200 rounded" />
      </div>
    );
  }
  if (error) return <p className="text-red-600">Error: {error.message}</p>;
  if (!trace) return <p className="text-gray-500">Trace not found.</p>;

  const citations = extractCitations(trace, config.features.citationSources);
  const llmContext = citations.length === 0 ? extractLlmContext(trace.spans) : [];
  const userQuery = trace.user_query ? unwrapLangChainJson(trace.user_query) : null;

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      {/* Back link */}
      <Link to="/queue" className="text-sm text-gray-500 hover:text-gray-700">
        ← Back to queue
      </Link>

      {/* Timestamp + app */}
      <div className="text-sm text-gray-500">
        {new Date(trace.started_at).toLocaleString()}
        {trace.app_name && <span className="ml-2">· {trace.app_name}</span>}
      </div>

      {/* User Query */}
      {userQuery && (
        <div className="bg-white border rounded-xl p-5">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">Question</p>
          <p className="text-gray-900 text-base">{userQuery}</p>
        </div>
      )}

      {/* Agent Response */}
      {trace.final_response && (
        <div className="bg-white border rounded-xl p-5">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">Response</p>
          <ResponseRenderer content={trace.final_response} />
        </div>
      )}

      {/* Citations */}
      {config.features.showCitations && citations.length > 0 && (
        <div className="bg-white border rounded-xl p-5">
          <CitationList citations={citations} />
        </div>
      )}

      {/* LLM Context (shown when no citations — shows what was sent to the model) */}
      {config.features.showCitations && citations.length === 0 && llmContext.length > 0 && (
        <div className="bg-gray-50 border rounded-xl p-5">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-3">Context sent to model</p>
          <div className="space-y-2">
            {llmContext.map((msg, i) => (
              <div key={i} className="text-sm">
                <span className="font-medium text-gray-500 capitalize">{msg.role}:</span>{' '}
                <span className="text-gray-700 whitespace-pre-wrap">{msg.content}</span>
              </div>
            ))}
          </div>
        </div>
      )}


      {/* Feedback Form */}
      <div className="bg-white border rounded-xl p-5">
        <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-3">Your Feedback</p>
        {feedbackDone ? (
          <div className="text-center py-4 space-y-3">
            <p className="text-green-700 font-medium">Thank you for your feedback!</p>
            <button
              onClick={() => navigate('/queue')}
              className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors"
            >
              Review Next →
            </button>
          </div>
        ) : (
          <FeedbackForm traceId={traceId!} onSuccess={() => setFeedbackDone(true)} />
        )}
      </div>

      {/* Span Tree (developer mode) */}
      {config.features.showSpanTree && (
        <details className="bg-white border rounded-xl p-5">
          <summary className="text-xs font-medium text-gray-400 uppercase tracking-wide cursor-pointer">
            Span Tree ({trace.spans.length} spans)
          </summary>
          <div className="mt-3">
            <SpanTree spans={trace.spans} />
          </div>
        </details>
      )}
    </div>
  );
}
