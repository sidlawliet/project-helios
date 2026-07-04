export interface Repository {
  id: string;
  name: string;
  url: string;
  status: string;
  branch: string;
  file_count: number;
  language_stats: Record<string, number> | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface Analysis {
  id: string;
  repository_id: string;
  status: string;
  overall_progress: number;
  result_summary: {
    total_findings: number;
    agents_completed: number;
    agents_total: number;
  } | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface Finding {
  id: string;
  agent_run_id: string;
  file_path: string | null;
  category: string;
  severity: string;
  title: string;
  description: string | null;
  code_snippet: string | null;
  line_start: number | null;
  line_end: number | null;
  effort_hours: number | null;
  suggestion: string | null;
}
