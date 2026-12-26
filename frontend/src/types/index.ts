export type UserRole = 'fan' | 'admin';

export interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  created_at?: string;
}

export interface BatterStat {
  name: string;
  runs: number;
  balls: number;
  fours: number;
  sixes: number;
  out: boolean;
  dismissal: string | null;
  strike_rate: number;
}

export interface BowlerStat {
  name: string;
  legal_balls: number;
  overs: string;
  runs: number;
  wickets: number;
  wides: number;
  no_balls: number;
  dots: number;
  economy: number;
}

export interface RecentBallChip {
  seq: number;
  over: number;
  ball_in_over: number;
  label: string;
  total_runs: number;
  is_wicket: boolean;
  is_legal: boolean;
  is_boundary: boolean;
  runs_bat: number;
}

export interface FallOfWicket {
  wicket: number;
  score: number;
  overs: string;
  batter: string;
  bowler: string;
  type: string;
  seq: number;
  over: number;
  innings?: number;
  team?: string;
}

export interface Partnership {
  runs: number;
  balls: number;
  batters: string[];
  active?: boolean;
}

export interface OverSummary {
  over: number;
  runs: number;
  bowler: string;
  score_after: string;
}

export interface InningsState {
  innings: number;
  batting_team: string;
  batting_short: string;
  bowling_team: string;
  bowling_short: string;
  target: number | null;
  runs: number;
  wickets: number;
  legal_balls: number;
  overs: string;
  run_rate: number;
  required_run_rate: number | null;
  extras: { total: number; wides: number; no_balls: number; byes: number; leg_byes: number };
  fours: number;
  sixes: number;
  dots: number;
  completed: boolean;
  striker: string;
  non_striker: string;
  current_bowler: string;
  current_bowler_stats: BowlerStat;
  active_batters: BatterStat[];
  batters: BatterStat[];
  bowlers: BowlerStat[];
  fall_of_wickets: FallOfWicket[];
  current_partnership: Partnership;
  partnerships: Partnership[];
  over_summaries: OverSummary[];
  recent_balls: RecentBallChip[];
}

export interface Scoreboard {
  match_id: string;
  title: string;
  short_title: string;
  venue: string;
  status: 'live' | 'completed';
  cycle: number;
  seq: number;
  max_overs: number;
  current_innings: number;
  current_over: number;
  next_over: number | null;
  completed_overs: number;
  balls_in_current_over: number;
  balls_until_lock: number;
  batting_team: string;
  batting_short: string;
  bowling_team: string;
  bowling_short: string;
  runs: number;
  wickets: number;
  overs: string;
  legal_balls: number;
  run_rate: number;
  target: number | null;
  required_run_rate: number | null;
  runs_needed: number | null;
  balls_remaining: number | null;
  extras: { total: number; wides: number; no_balls: number; byes: number; leg_byes: number };
  fours: number;
  sixes: number;
  dots: number;
  striker: string;
  non_striker: string;
  current_bowler: string;
  current_bowler_stats: BowlerStat;
  active_batters: BatterStat[];
  current_partnership: Partnership;
  recent_balls: RecentBallChip[];
  over_summaries: OverSummary[];
  result_text: string | null;
  innings: InningsState[];
  prediction_target: { cycle: number; innings: number; over: number } | null;
  updated_at: string;
}

export interface CommentaryItem {
  seq: number;
  innings: number;
  over: number;
  display_over: string;
  label: string;
  batter: string;
  bowler: string;
  runs_bat: number;
  total_runs: number;
  is_wicket: boolean;
  is_legal: boolean;
  score_after?: string;
  commentary: string | null;
  commentary_source: string | null;
  timestamp: string;
}

export interface PulseSwing {
  seq: number;
  over: string;
  innings: number;
  delta: number;
  momentum_after: number;
  reason: string;
}

export interface MatchPulse {
  momentum_score: number;
  pressure_index: number;
  trend: 'rising' | 'falling' | 'steady';
  trend_delta?: number;
  label: string;
  dominant_side: 'batting' | 'bowling' | 'balanced';
  explanation: string;
  window_balls?: number;
  window_runs?: number;
  window_wickets?: number;
  window_boundaries?: number;
  window_dots?: number;
  timeline: { seq: number; over: string; momentum: number; pressure: number; label: string }[];
  swings: PulseSwing[];
  disclaimer?: string;
}

export interface InningsRecapSummary {
  match_id: string;
  cycle: number;
  innings: number;
  batting_team: string;
  score: string;
  overs: string;
  run_rate: number;
  summary: string;
  highlights: string[];
  source: string;
}

export interface MatchRecap {
  match_id: string;
  cycle: number;
  status: string;
  key_boundaries: { seq: number; innings: number; over: string; batter: string; bowler: string; runs: number }[];
  wickets: FallOfWicket[];
  partnerships: Partnership[];
  key_overs: OverSummary[];
  momentum_swings: PulseSwing[];
  innings_summaries: InningsRecapSummary[];
  live_highlights: string[];
}

export type PredictionBucket = '0-5' | '6-10' | '11+';

export interface PredictionRecord {
  id: string;
  match_id: string;
  cycle: number;
  user_id: string;
  username: string;
  innings: number;
  over: number;
  bucket: PredictionBucket;
  status: 'pending' | 'scored';
  actual_runs: number | null;
  actual_bucket: string | null;
  points: number;
  outcome: 'exact' | 'adjacent' | 'miss' | null;
  created_at: string;
  scored_at: string | null;
}

export interface LeaderboardRow {
  rank: number;
  user_id: string;
  username: string;
  total_points: number;
  correct_predictions: number;
  adjacent_predictions: number;
  scored_predictions: number;
  total_predictions: number;
  accuracy: number;
  iq_points: number;
  is_current_user: boolean;
}

export interface ChatMessage {
  id: string;
  match_id: string;
  user_id: string;
  username: string;
  role: UserRole;
  text: string;
  created_at: string;
}

export interface IQQuestion {
  id: string;
  match_id: string;
  cycle: number;
  innings: number;
  over: number;
  question: string;
  options: string[];
  points: number;
  created_at: string;
  answered: boolean;
  user_answer: {
    option_index: number;
    is_correct: boolean;
    points: number;
    correct_index: number;
    explanation: string;
  } | null;
}

export interface MatchSummary {
  match_id: string;
  title: string;
  short_title: string;
  series?: string;
  venue: string;
  format: string;
  status: string;
  cycle: number;
  seq: number;
  current_innings: number;
  current_over: number;
  next_over: number | null;
  batting_team: string;
  batting_short: string;
  bowling_short: string;
  runs: number;
  wickets: number;
  overs: string;
  run_rate: number;
  target: number | null;
  viewers: number;
}
