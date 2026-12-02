import raw from './year.json';

// The one file the app reads. `scripts/merge.py` writes it from the parsed sources; the copy that
// ships with the template is made-up sample data so the app runs before you have any of your own.
// Every block except `totals`, `clock`, `languages`, `repos`, `heat` and `status` is optional:
// a story whose data is missing is left out.

export type StatusId = 'night' | 'dawn' | 'weekend' | 'streak' | 'agents' | 'steady';

export interface Agent {
  id: string; name: string; prompts: number; sessions: number; hours: number; tool_calls: number;
  first: string; last: string; streak: number; monthly: number[];
}
export interface Model { name: string; tool: string; output: number; count: number; count_label: string; cached: number; share: number }

export interface YearData {
  sample?: boolean;
  name?: string;
  year: number;
  totals: {
    commits: number; repos: number; active_days: number; window_days: number;
    prompts?: number; tool_calls?: number; agent_hours?: number; ai_coauthored?: number;
  };
  first_commit?: { repo: string; day: string; time: string; hour: number; subject: string };
  clock: {
    peak_hour: number; night_commits: number; night_prompts: number; night_share: number; dawn_share: number;
    weekend_share: number; top_weekday: string;
    latest?: { time: string; day: string; repo: string; subject: string };
  };
  languages: { count: number; rows: { name: string; lines: number; repos: number }[] };
  repos: { name: string; lane: string; commits: number; active_days: number; language: string | null }[];
  big_day?: { day: string; commits: number; top_repo: string; top_repo_commits: number; hour_commits?: number; session_tool_calls?: number };
  heat: { weekly: number[]; hot_month: string; streak_days: number; gap_days: number; busiest_week_commits: number };
  agents?: {
    list: Agent[]; switch_month?: string; models: Model[]; tools: { name: string; calls: number }[];
    openers: [string, number][]; manners?: { please: number; thanks: number; interruptions: number }; median_words?: number;
  };
  github?: { since: string; yearly: Record<string, number>; contributions: number; prs_merged: number; repos_created: number };
  launches?: { name: string; tag: string; label: string; date: string; fact: string }[];
  status: { id: StatusId };
  quote?: { text: string; note?: string };
}

export const data = raw as unknown as YearData;

// Two switches for trying things out and for recording:
//   ?status=dawn   show another builder status (night, dawn, weekend, streak, agents, steady)
//   ?still         hold the film grain still, which keeps a GIF small
const query = new URLSearchParams(location.search);
const pick = query.get('status');
if (pick) data.status = { id: pick as StatusId };
if (query.has('still')) document.documentElement.classList.add('still');
