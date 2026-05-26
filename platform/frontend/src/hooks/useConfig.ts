import { createContext, useContext } from 'react';
import { useQuery } from '@tanstack/react-query';
import type { AppConfig } from '../types';

const DEFAULT_CONFIG: AppConfig = {
  branding: { appName: 'AI Review Portal', logo: null, primaryColor: '#2563eb' },
  features: { showCitations: true, citationSources: ['retrieval', 'tool', 'metadata'], showSpanTree: false, markdownResponse: true, feedbackDashboard: true },
  labels: { verdictUp: 'Helpful', verdictDown: 'Not helpful', verdictNeutral: 'Unsure', queueTitle: 'Review Queue', feedbackTitle: 'Feedback Dashboard' },
};

async function fetchConfig(): Promise<AppConfig> {
  const res = await fetch('/config.json');
  if (!res.ok) return DEFAULT_CONFIG;
  return res.json();
}

export function useConfigQuery() {
  return useQuery({
    queryKey: ['config'],
    queryFn: fetchConfig,
    staleTime: Infinity,
  });
}

export const ConfigContext = createContext<AppConfig>(DEFAULT_CONFIG);

export function useConfig(): AppConfig {
  return useContext(ConfigContext);
}
