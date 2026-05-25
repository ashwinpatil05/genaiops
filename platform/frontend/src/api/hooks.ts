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
