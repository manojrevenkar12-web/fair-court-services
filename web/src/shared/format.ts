export const pct = (v: number | null | undefined, d = 0) => (v == null ? "–" : `${(100 * v).toFixed(d)}%`);
export const num = (v: number | null | undefined, d = 1) => (v == null ? "–" : v.toFixed(d));
export const DESIGN_ORDER = ["today", "ratings_rules", "platform", "platform_frozen", "platform_no_shadow_pool",
  "platform_leaky_features", "platform_rep_matchmaking"];
export const tone = (k: string) => (k === "platform" ? "platform" : k === "today" ? "today" : "other");
