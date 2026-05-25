import { useAnnotations } from '../api/hooks';

export function PriorAnnotations({ traceId }: { traceId: string }) {
  const { data: annotations, isLoading } = useAnnotations(traceId);

  if (isLoading) return <p className="text-sm text-gray-500">Loading...</p>;
  if (!annotations || annotations.length === 0) return null;

  return (
    <div className="mt-6">
      <h3 className="text-sm font-medium text-gray-700 mb-2">Prior Annotations</h3>
      <div className="space-y-2">
        {annotations.map((a) => (
          <div key={a.annotation_id} className="border rounded-lg p-3 bg-gray-50 text-sm">
            <div className="flex gap-2 items-center mb-1">
              <span className="font-medium">{a.verdict.replace('_', ' ')}</span>
              <span className="text-gray-400">·</span>
              <span className="text-gray-500">{a.reviewer_id}</span>
              <span className="text-gray-400">·</span>
              <span className="text-gray-500">{new Date(a.created_at).toLocaleString()}</span>
            </div>
            {Object.keys(a.dimensions).length > 0 && (
              <div className="text-gray-600">
                {Object.entries(a.dimensions).map(([k, v]) => (
                  <span key={k} className="mr-3">
                    {k.replace(/_/g, ' ')}: <strong>{String(v)}</strong>
                  </span>
                ))}
              </div>
            )}
            {a.freeform_comment && (
              <p className="text-gray-600 mt-1 italic">"{a.freeform_comment}"</p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
