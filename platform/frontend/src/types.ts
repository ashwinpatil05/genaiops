export interface TraceListItem {
  trace_id: string;
  app_name: string | null;
  status: string;
  user_query: string | null;
  final_response: string | null;
  started_at: string;
  ingested_at: string;
}

export interface QueueResponse {
  items: TraceListItem[];
  total_unannotated: number;
}

export interface Span {
  span_id: string;
  parent_span_id: string | null;
  kind: string;
  name: string;
  started_at: string;
  ended_at: string;
  status: string;
  duration_ms: number;
  attributes: Record<string, unknown>;
  events: unknown[];
  _scope: { name: string; version: string };
}

export interface TraceDetail {
  trace_id: string;
  app_name: string | null;
  status: string;
  user_query: string | null;
  final_response: string | null;
  started_at: string;
  ended_at: string | null;
  ingested_at: string;
  annotation_status: string;
  metadata: Record<string, unknown>;
  spans: Span[];
}

export interface Annotation {
  annotation_id: string;
  trace_id: string;
  reviewer_id: string;
  verdict: string;
  dimensions: Record<string, unknown>;
  freeform_comment: string | null;
  created_at: string;
}

export interface DimensionSpec {
  type: 'int' | 'enum';
  min?: number;
  max?: number;
  values?: string[];
}

export interface Taxonomy {
  verdict: string[];
  dimensions: Record<string, DimensionSpec>;
}

export interface AppConfig {
  branding: {
    appName: string;
    logo: string | null;
    primaryColor: string;
  };
  features: {
    showCitations: boolean;
    citationSources: ('retrieval' | 'tool' | 'metadata')[];
    showSpanTree: boolean;
    markdownResponse: boolean;
    feedbackDashboard: boolean;
  };
  labels: {
    verdictUp: string;
    verdictDown: string;
    verdictNeutral: string;
    queueTitle: string;
    feedbackTitle: string;
  };
}
