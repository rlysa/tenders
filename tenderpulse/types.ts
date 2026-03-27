
export enum PipelineStatus {
  CREATED = 'created',
  STARTED = 'started',
  SEARCHING = 'searching',
  PROCESSING = 'processing',
  FINISHED = 'finished',
  ERROR = 'error'
}

export interface Template {
  id: number;
  name: string;
  url: string;
  user_id: number;
  create_date: string;
  last_scan_date: string | null;
  start_at?: string | null;
  status: string;
  success: boolean | null;
  last_run_cost?: number;
  run_cost?: number;
}

export interface Tender {
  id: number;
  url: string;
  name: string;
  customer: string;
  cost: number | null;
  template_id: number;
  status: string;
  extract_at?: string;
  relevance_score?: number;
  is_match?: boolean;
  reason?: string;
  summary?: string;
}

export interface RunHistory {
  id: number;
  template_id: number;
  template_name: string;
  start_at: string;
  end_at: string;
  found: number;
  relevant: number;
  cost: number;
}

export interface User {
  id: number;
  tg_id: number;
  role: 1 | 2;
  access: 0 | 1;
  username?: string;
}
