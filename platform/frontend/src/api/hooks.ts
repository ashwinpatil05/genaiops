import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { get, post } from './client';
import type { Annotation, QueueResponse, Taxonomy, TraceDetail } from '../types';

export function useQueue(app?: string) {
  const params = app ? `?app=${encodeURIComponent(app)}` : '';
  return useQuery({
    queryKey: ['queue', app],
    queryFn: () => get<QueueResponse>(`/v1/queue${params}`),
    refetchInterval: 10000,
  });
}

export function useTrace(traceId: string) {
  return useQuery({
    queryKey: ['trace', traceId],
    queryFn: () => get<TraceDetail>(`/v1/traces/${traceId}`),
  });
}

export function useAnnotations(traceId: string) {
  return useQuery({
    queryKey: ['annotations', traceId],
    queryFn: () => get<Annotation[]>(`/v1/traces/${traceId}/annotations`),
  });
}

export function useTaxonomy() {
  return useQuery({
    queryKey: ['taxonomy'],
    queryFn: () => get<Taxonomy>('/v1/taxonomy'),
    staleTime: Infinity,
  });
}

export function useSubmitAnnotation(traceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { verdict: string; dimensions: Record<string, unknown>; freeform_comment?: string }) =>
      post<Annotation>(`/v1/traces/${traceId}/annotations`, body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['queue'] });
      queryClient.invalidateQueries({ queryKey: ['trace', traceId] });
      queryClient.invalidateQueries({ queryKey: ['annotations', traceId] });
    },
  });
}

export function useNextTrace() {
  return useQuery({
    queryKey: ['queue', 'next'],
    queryFn: () => get<TraceDetail>('/v1/queue/next'),
    enabled: false,
  });
}

export interface FeedbackItem {
  trace_id: string;
  app_name: string | null;
  user_query: string | null;
  final_response: string | null;
  started_at: string;
  verdict: string;
  dimensions: Record<string, unknown>;
  freeform_comment: string | null;
  reviewer_id: string;
  annotated_at: string;
}

export interface FeedbackResponse {
  items: FeedbackItem[];
  total: number;
}

export interface FeedbackStats {
  total_annotated: number;
  thumbs_up: number;
  thumbs_down: number;
  neutral: number;
  dimension_averages: Record<string, number>;
}

export function useFeedback(params: { app?: string; verdict?: string; offset?: number; limit?: number }) {
  const searchParams = new URLSearchParams();
  if (params.app) searchParams.set('app', params.app);
  if (params.verdict) searchParams.set('verdict', params.verdict);
  if (params.offset) searchParams.set('offset', String(params.offset));
  if (params.limit) searchParams.set('limit', String(params.limit));
  const qs = searchParams.toString();

  return useQuery({
    queryKey: ['feedback', params],
    queryFn: () => get<FeedbackResponse>(`/v1/feedback${qs ? '?' + qs : ''}`),
  });
}

export function useFeedbackStats(app?: string) {
  const qs = app ? `?app=${encodeURIComponent(app)}` : '';
  return useQuery({
    queryKey: ['feedback-stats', app],
    queryFn: () => get<FeedbackStats>(`/v1/feedback/stats${qs}`),
  });
}
