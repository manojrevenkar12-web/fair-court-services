import type { Split } from "../../shared/types";
import { DESIGN_ORDER, num, pct, tone } from "../../shared/format";
import styles from "./Integrity.module.css";

const W = 760, H = 320, P = { l: 56, r: 24, t: 16, b: 44 };

/** Each design's integrity trade-off: how often honest players meet a cheater against how many honest players are wrongly banned. */
export function Integrity({ s, names }: { s: Split; names: Record<string, string> }) {
  const pts = DESIGN_ORDER.filter((k) => s.designs[k]).map((k) => ({
    k, x: s.designs[k].cheat_exposure.mean ?? 0, y: s.designs[k].false_bans_per_10k.mean ?? 0,
  }));
  const xmax = Math.max(...pts.map((p) => p.x)) * 1.15, ymax = Math.max(...pts.map((p) => p.y), 1) * 1.2;
  const X = (v: number) => P.l + (v / xmax) * (W - P.l - P.r);
  const Y = (v: number) => H - P.b - (v / ymax) * (H - P.t - P.b);
  const sorted = [...pts].sort((a, b) => Y(a.y) - Y(b.y));
  const ly: Record<string, number> = {};
  let last = -Infinity;
  for (const p of sorted) { ly[p.k] = Math.max(Y(p.y) + 4, last + 14); last = ly[p.k]; }
  return (
    <figure className={styles.fig}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Games against a cheater by false bans, per design">
        {[0, 0.5, 1].map((f) => <g key={f}><line x1={P.l} x2={W - P.r} y1={Y(f * ymax / 1.2)} y2={Y(f * ymax / 1.2)} className={styles.grid} />
          <text x={P.l - 6} y={Y(f * ymax / 1.2) + 4} textAnchor="end" className={styles.tick}>{num(f * ymax / 1.2, 0)}</text></g>)}
        {[0, 0.5, 1].map((f) => <text key={f} x={X(f * xmax / 1.15)} y={H - 22} textAnchor="middle" className={styles.tick}>{pct(f * xmax / 1.15)}</text>)}
        <text x={(W + P.l) / 2} y={H - 4} textAnchor="middle" className={styles.axis}>honest games against a cheater (left is better)</text>
        <text x={14} y={H / 2} transform={`rotate(-90 14 ${H / 2})`} textAnchor="middle" className={styles.axis}>false bans per 10k honest (lower is better)</text>
        {pts.map((p) => (
          <g key={p.k}>
            <title>{`${names[p.k]}: ${pct(p.x, 1)} of honest games against a cheater, ${num(p.y, 1)} false bans per 10k`}</title>
            <circle cx={X(p.x)} cy={Y(p.y)} r={p.k === "platform" ? 8 : 6} className={`${styles.dot} ${styles[tone(p.k)]}`} />
            <text x={X(p.x) > W * 0.62 ? X(p.x) - 12 : X(p.x) + 12} y={ly[p.k]}
              textAnchor={X(p.x) > W * 0.62 ? "end" : "start"} className={styles.label}>{names[p.k]}</text>
          </g>
        ))}
      </svg>
    </figure>
  );
}
