import type { Day, Split } from "../../shared/types";
import { num } from "../../shared/format";
import styles from "./Health.module.css";

const W = 760, H = 200, P = { l: 48, r: 150, t: 12, b: 28 };

function Lines({ title, series, get, lo, hi, ticks, shocks, fmt, threshold }: {
  title: string; series: { key: string; label: string; cls: string; days: Day[] }[];
  get: (d: Day) => number | null; lo: number; hi: number; ticks: number[]; shocks: number[]; fmt: (v: number) => string;
  threshold?: { value: number; label: string };
}) {
  const days = series[0].days;
  const d0 = days[0].day, d1 = days[days.length - 1].day;
  const X = (d: number) => P.l + ((d - d0) / Math.max(d1 - d0, 1)) * (W - P.l - P.r);
  const Y = (v: number) => H - P.b - ((Math.min(Math.max(v, lo), hi) - lo) / (hi - lo)) * (H - P.t - P.b);
  return (
    <figure className={styles.fig}>
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title}>
        {ticks.map((t) => (
          <g key={t}><line x1={P.l} x2={W - P.r} y1={Y(t)} y2={Y(t)} className={styles.grid} />
            <text x={P.l - 6} y={Y(t) + 4} textAnchor="end" className={styles.tick}>{fmt(t)}</text></g>
        ))}
        {threshold && (
          <g><line x1={P.l} x2={W - P.r} y1={Y(threshold.value)} y2={Y(threshold.value)} className={styles.threshold} />
            <text x={W - P.r + 8} y={Y(threshold.value) + 4} className={styles.tick}>{threshold.label}</text></g>
        )}
        {shocks.map((d) => (
          <g key={d}><line x1={X(d)} x2={X(d)} y1={P.t} y2={H - P.b} className={styles.shock} />
            <text x={X(d) + 4} y={P.t + 10} className={styles.tick}>shock, day {d}</text></g>
        ))}
        {[d0, Math.round((d0 + d1) / 2), d1].map((d) => <text key={d} x={X(d)} y={H - 8} textAnchor="middle" className={styles.tick}>day {d}</text>)}
        {series.map(({ key, label, cls, days: ds }) => {
          const pts = ds.map((d) => [d.day, get(d)] as const).filter(([, v]) => v != null) as [number, number][];
          if (!pts.length) return null;
          const path = pts.map(([d, v], i) => `${i ? "L" : "M"}${X(d).toFixed(1)},${Y(v).toFixed(1)}`).join("");
          const [ld, lv] = pts[pts.length - 1];
          return (
            <g key={key}><path d={path} className={`${styles.line} ${styles[cls]}`} />
              <text x={X(ld) + 8} y={Y(lv) + 4} className={styles.end}>{label}</text></g>
          );
        })}
      </svg>
    </figure>
  );
}

/** Live ranking quality and drift of the serving model, day by day, on the first season. */
export function Health({ s, names }: { s: Split; names: Record<string, string> }) {
  const keys = ["platform", "platform_frozen"].filter((k) => s.timeline[k]?.length);
  if (!keys.length) return <p>No model timeline in this report.</p>;
  const short: Record<string, string> = { platform: names.platform, platform_frozen: "Never retrained" };
  const series = keys.map((k) => ({ key: k, label: short[k], cls: k === "platform" ? "platform" : "other", days: s.timeline[k] }));
  const top = Math.max(0.5, ...series.flatMap((x) => x.days.map((d) => d.psi)));
  const hi = Math.ceil(top * 2) / 2;
  return (
    <div className={styles.grid}>
      <Lines title="Live AUC against the answer key" series={series} get={(d) => d.online_auc} lo={0.5} hi={1}
        ticks={[0.5, 0.75, 1]} shocks={s.shock_days} fmt={(v) => num(v, 2)} />
      <Lines title="Largest feature drift (PSI) against the serving model's training data" series={series}
        get={(d) => d.psi} lo={0} hi={hi} ticks={[0, hi / 2, hi]} shocks={s.shock_days} fmt={(v) => num(v, 1)}
        threshold={{ value: 0.2, label: "retrain at 0.2" }} />
    </div>
  );
}
