import { useState } from 'react';
import { useTaxonomy, useSubmitAnnotation } from '../api/hooks';
import type { DimensionSpec } from '../types';

export function AnnotationForm({ traceId, onSuccess }: { traceId: string; onSuccess?: () => void }) {
  const { data: taxonomy } = useTaxonomy();
  const mutation = useSubmitAnnotation(traceId);
  const [verdict, setVerdict] = useState('');
  const [dimensions, setDimensions] = useState<Record<string, unknown>>({});
  const [comment, setComment] = useState('');

  if (!taxonomy) return <p className="text-sm text-gray-500">Loading taxonomy...</p>;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!verdict) return;
    mutation.mutate(
      { verdict, dimensions, freeform_comment: comment || undefined },
      { onSuccess }
    );
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">Verdict</label>
        <div className="flex gap-3">
          {taxonomy.verdict.map((v) => (
            <label key={v} className="flex items-center gap-1.5 text-sm cursor-pointer">
              <input
                type="radio"
                name="verdict"
                value={v}
                checked={verdict === v}
                onChange={() => setVerdict(v)}
                className="text-blue-600"
              />
              {v.replace('_', ' ')}
            </label>
          ))}
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">Dimensions</label>
        <div className="space-y-3">
          {Object.entries(taxonomy.dimensions).map(([key, spec]) => (
            <DimensionInput
              key={key}
              name={key}
              spec={spec}
              value={dimensions[key]}
              onChange={(v) => setDimensions({ ...dimensions, [key]: v })}
            />
          ))}
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Comment</label>
        <textarea
          className="w-full border rounded-md p-2 text-sm"
          rows={3}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          placeholder="Optional freeform notes..."
        />
      </div>

      <button
        type="submit"
        disabled={!verdict || mutation.isPending}
        className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {mutation.isPending ? 'Submitting...' : 'Submit Annotation'}
      </button>

      {mutation.isSuccess && (
        <p className="text-sm text-green-600">Saved!</p>
      )}
      {mutation.isError && (
        <p className="text-sm text-red-600">Error: {mutation.error.message}</p>
      )}
    </form>
  );
}

function DimensionInput({
  name,
  spec,
  value,
  onChange,
}: {
  name: string;
  spec: DimensionSpec;
  value: unknown;
  onChange: (v: unknown) => void;
}) {
  const label = name.replace(/_/g, ' ');

  if (spec.type === 'int') {
    return (
      <div className="flex items-center gap-3">
        <span className="text-sm text-gray-600 w-40 capitalize">{label}</span>
        <div className="flex gap-1">
          {Array.from({ length: spec.max! - spec.min! + 1 }, (_, i) => spec.min! + i).map((n) => (
            <button
              key={n}
              type="button"
              onClick={() => onChange(n)}
              className={`w-8 h-8 text-sm rounded border ${
                value === n ? 'bg-blue-600 text-white border-blue-600' : 'hover:bg-gray-100'
              }`}
            >
              {n}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (spec.type === 'enum') {
    return (
      <div className="flex items-center gap-3">
        <span className="text-sm text-gray-600 w-40 capitalize">{label}</span>
        <select
          className="border rounded px-2 py-1 text-sm"
          value={String(value || '')}
          onChange={(e) => onChange(e.target.value || undefined)}
        >
          <option value="">—</option>
          {spec.values!.map((v) => (
            <option key={v} value={v}>
              {v.replace(/_/g, ' ')}
            </option>
          ))}
        </select>
      </div>
    );
  }

  return null;
}
