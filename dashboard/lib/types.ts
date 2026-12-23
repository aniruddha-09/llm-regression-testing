export type Score = {
  name: string;
  value: number;
  passed: boolean;
};

export type CaseResult = {
  case_id: string;
  tags: string[];
  severity: string;
  error: string | null;
  generation: {
    text: string;
    latency_ms: number;
    retrieved_context: string[];
  };
  scores: Score[];
};

export type RunFile = {
  metadata: {
    run_id: string;
    suite_name: string;
    model: string;
    git_sha: string;
    prompt_version: string;
    dataset_hash: string;
    started_at: string;
    extra?: { variant?: string };
  };
  aggregates: {
    pass_rate: number;
    n_cases: number;
    n_passed: number;
    n_errors: number;
    means: Record<string, number>;
    by_tag: Record<string, Record<string, number>>;
  };
  cases: CaseResult[];
};

export type RunIndex = {
  runs: Array<{
    file: string;
    run_id: string;
    variant: string;
    model: string;
    git_sha: string;
    pass_rate: number;
    means: Record<string, number>;
    started_at: string;
  }>;
};
