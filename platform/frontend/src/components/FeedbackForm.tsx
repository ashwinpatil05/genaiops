import { useState } from 'react';
import { useConfig } from '../hooks/useConfig';
import { useTaxonomy, useSubmitAnnotation } from '../api/hooks';
import type { DimensionSpec } from '../types';

interface Props {
  traceId: string;
  onSuccess: () => void;
}

export function FeedbackForm({ traceId, onSuccess }: Props) {
  const config = useConfig();
  const { data: taxonomy, isLoading: taxLoading } = useTaxonomy();
  const mutation = useSubmitAnnotation(traceId);

  const [verdict, setVerdict] = useState<string>('');
  const [dimensions, setDimensions] = useState<Record<string, unknown>>({});
  const [comment, setComment] = useState('');

  if (taxLoading || !taxonomy) {
    return <p className="text-sm text-gray-500">Loading...</p>;
  }

  const verdictOptions = [
    { value: 'thumbs_up', label: config.labels.verdictUp, icon: '👍', color: 'border-green-300 bg-green-50 text-green-800' },
    { value: 'thumbs_down', label: config.labels.verdictDown, icon: '👎', color: 'border-red-300 bg-red-50 text-red-800' },
    { value: 'neutral', label: config.labels.verdictNeutral, icon: '🤷', color: 'border-gray-300 bg-gray-50 text-gray-800' },
  ];

  function handleSubmit() {
    if (!verdict) return;
    mutation.mutate(
      { verdict, dimensions, freeform_comment: comment || null },
      { onSuccess }
    );
  }

  function setDimension(key: string, value: unknown) {
    setDimensions((prev) => ({ ...prev, [key]: value }));
  }

  const formatDimensionLabel = (key: string) =>
    key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());

  return (
    <div className="space-y-5">
      {/* Verdict */}
      <div>
        <p className="text-sm font-medium text-gray-700 mb-2">How was this response?</p>
        <div className="flex gap-3">
          {verdictOptions.map((opt) => (
            <button
              key={opt.value}
              onClick={() => setVerdict(opt.value)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-lg border-2 text-sm font-medium transition-all ${
                verdict === opt.value
                  ? opt.color + ' ring-2 ring-offset-1 ring-blue-400'
                  : 'border-gray-200 bg-white text-gray-600 hover:border-gray-300'
              }`}
            >
              <span className="text-lg">{opt.icon}</span>
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Dimensions */}
      {Object.keys(taxonomy.dimensions).length > 0 && (
        <div className="space-y-3">
          <p className="text-sm font-medium text-gray-700">
            Additional feedback <span className="text-gray-400 font-normal">(optional)</span>
          </p>
          {Object.entries(taxonomy.dimensions).map(([key, spec]) => (
            <DimensionInput
              key={key}
              name={key}
              label={formatDimensionLabel(key)}
              spec={spec}
              value={dimensions[key]}
              onChange={(v) => setDimension(key, v)}
            />
          ))}
        </div>
      )}

      {/* Comment */}
      <div>
        <label className="text-sm font-medium text-gray-700 block mb-1">
          Comments <span className="text-gray-400 font-normal">(optional)</span>
        </label>
        <textarea
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          placeholder="Any additional context for the development team..."
          className="w-full border rounded-lg px-3 py-2 text-sm resize-none h-20 focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
        />
      </div>

      {/* Submit */}
      <button
        onClick={handleSubmit}
        disabled={!verdict || mutation.isPending}
        className="px-5 py-2.5 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        {mutation.isPending ? 'Submitting...' : 'Submit Feedback'}
      </button>

      {mutation.isError && (
        <p className="text-sm text-red-600">
          Error: {(mutation.error as Error).message}
        </p>
      )}
    </div>
  );
}

function DimensionInput({
  name,
  label,
  spec,
  value,
  onChange,
}: {
  name: string;
  label: string;
  spec: DimensionSpec;
  value: unknown;
  onChange: (v: unknown) => void;
}) {
  if (spec.type === 'int') {
    const min = spec.min ?? 1;
    const max = spec.max ?? 5;
    const range = Array.from({ length: max - min + 1 }, (_, i) => min + i);

    return (
      <div>
        <label className="text-sm text-gray-600 block mb-1">{label} ({min}–{max})</label>
        <div className="flex gap-1.5">
          {range.map((n) => (
            <button
              key={n}
              onClick={() => onChange(n)}
              className={`w-8 h-8 rounded-md text-sm font-medium transition-colors ${
                value === n
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {n}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (spec.type === 'enum' && spec.values) {
    return (
      <div>
        <label className="text-sm text-gray-600 block mb-1">{label}</label>
        <select
          value={String(value ?? '')}
          onChange={(e) => onChange(e.target.value || undefined)}
          className="border rounded-md px-2.5 py-1.5 text-sm text-gray-700 focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
        >
          <option value="">— Select —</option>
          {spec.values.map((v) => (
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
