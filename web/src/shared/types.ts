export interface CI { mean: number | null; lo: number | null; hi: number | null; n: number }
export type Metric =
  | "fair_share" | "lopsided_share" | "smurf_lopsided" | "cheat_exposure" | "afk_exposure" | "retention"
  | "honest_games" | "abusers_banned" | "days_to_ban" | "false_bans_per_10k" | "honest_shadow_days_per_1k"
  | "review_precision" | "review_backlog" | "online_auc" | "online_auc_before_shock" | "online_auc_after_shock"
  | "offline_auc" | "promotions" | "rejections" | "drift_retrains";
export interface Day { day: number; online_auc: number | null; psi: number; shadowed_honest: number; shadowed_abusers: number }
export interface Split {
  split: string; seeds: number[];
  designs: Record<string, Record<Metric, CI>>;
  paired: Record<string, CI>;
  timeline: Record<string, Day[]>;
  shock_days: number[];
}
export interface Lat { p50_ms: number; p95_ms: number; p99_ms: number; n: number }
export interface Load { requests: number; concurrency: number; throughput_rps: number; errors: number; lobby: Lat; score: Lat }
export interface Serving { one_at_a_time: Load; under_load: Load; note: string }
export interface Claim { id: string; claim: string; value: number | boolean | null; against: number | boolean | null; passed: boolean }
export interface Report {
  primary: "dev" | "heldout"; dev: Split; heldout: Split | null; serving: Serving | null; claims: Claim[];
  names: Record<string, string>; what: Record<string, string>; shocks: { dev: string; heldout: string };
}
