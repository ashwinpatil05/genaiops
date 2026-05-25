import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTrace } from '../api/hooks';
import { StatusBadge } from '../components/StatusBadge';
import { SpanTree } from '../components/SpanTree';
import { AnnotationForm } from '../components/AnnotationForm';
import { PriorAnnotations } from '../components/PriorAnnotations';

export function TraceDetailPage() {
  const { traceId } = useParams<{ traceId: string }>();
  const { data: trace, isLoading, error } = useTrace(traceId!);
  const [annotationSaved, setAnnotationSaved] = useState(false);

  if (isLoading) return <p className="text-gray-500">Loading trace...</p>;
  if (error) return <p className="text-red-600">Error: {error.message}</p>;
  if (!trace) return <p className="text-gray-500">Trace not found.</p>;

  const duration = trace.ended_at
    ? ((new Date(trace.ended_at).getTime() - new Date(trace.started_at).getTime()) / 1000).toFixed(1)
    : null;

  return (
    <div className="space-y-6">
      <Link to="/queue" className="text-sm text-blue-600 hover:underline">
        ← Back to queue
      </Link>

      {/* Trace Header */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          <h1 className="text-lg font-semibold font-mono">
            {trace.trace_id.slice(0, 16)}…
          </h1>
          <StatusBadge status={trace.status} />
          <span className="text-sm text-gray-500">{trace.annotation_status}</span>
        </div>
        <div className="text-sm text-gray-600 space-x-2">
          <span>{new Date(trace.started_at).toLocaleString()}</span>
          {duration && <span>· {duration}s</span>}
          {trace.app_name && <span>· {trace.app_name}</span>}
        </div>
      </div>

      {/* Query / Response */}
      {(trace.user_query || trace.final_response) && (
        <div className="border rounded-lg p-4 space-y-2 bg-gray-50">
          {trace.user_query && (
            <div>
              <span className="text-xs font-medium text-gray-500 uppercase">User Query</span>
              <p className="text-sm text-gray-800 whitespace-pre-wrap">{trace.user_query}</p>
            </div>
          )}
          {trace.final_response && (
            <div>
              <span className="text-xs font-medium text-gray-500 uppercase">Final Response</span>
              <p className="text-sm text-gray-800 whitespace-pre-wrap">{trace.final_response}</p>
            </div>
          )}
        </div>
      )}

      {/* Span Tree */}
      <div>
        <h2 className="text-sm font-medium text-gray-700 mb-2">
          Spans ({trace.spans.length})
        </h2>
        <SpanTree spans={trace.spans} />
      </div>

      {/* Annotation Form */}
      <div className="border-t pt-6">
        <h2 className="text-sm font-medium text-gray-700 mb-3">Annotate</h2>
        {annotationSaved ? (
          <div className="text-sm text-green-600">
            Annotation saved.{' '}
            <Link to="/queue" className="text-blue-600 hover:underline">
              Back to queue
            </Link>
          </div>
        ) : (
          <AnnotationForm
            traceId={traceId!}
            onSuccess={() => setAnnotationSaved(true)}
          />
        )}
      </div>

      {/* Prior Annotations */}
      <PriorAnnotations traceId={traceId!} />
    </div>
  );
}
