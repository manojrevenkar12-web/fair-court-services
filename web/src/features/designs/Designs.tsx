import { useState } from "react";
import type { Metric, Split } from "../../shared/types";
import { DESIGN_ORDER, num, pct, tone } from "../../shared/format";
import styles from "./Designs.module.css";

const VIEWS: { key: Metric; label: string; fmt: (v: number | null) => string; better: "up" | "down" }[] = [
  { key: "fair_share", label: "Fair games", fmt: (v) => pct(v, 1), better: "up" },
  { key: "retention", label: "Players kept", fmt: (v) => pct(v, 1), better: "up" },
  { key: "cheat_exposure", label: "Games vs a cheater", fmt: (v) => pct(v, 1), better: "down" },
  { key: "false_bans_per_10k", label: "False bans per 10k", fmt: (v) => num(v, 1), better: "down" },
];

/** Every design on one metric at a time, sorted best first, with the 95% interval over seasons. */
export function Designs({ s, names, what }: { s: Split; names: Record<string, string>; what: Record<string, string> }) {
  const [view, setView] = useState(0);
  const v = VIEWS[view];
  const rows = DESIGN_ORDER.filter((k) => s.designs[k]).map((k) => ({ k, ci: s.designs[k][v.key] }))
    .sort((a, b) => ((a.ci.mean ?? 0) - (b.ci.mean ?? 0)) * (v.better === "up" ? -1 : 1));
  const max = Math.max(...rows.map((r) => r.ci.hi ?? r.ci.mean ?? 0), 1e-9);
  return (
    <div className={styles.wrap}>
      <div className={styles.tabs} role="radiogroup" aria-label="Metric">
        {VIEWS.map((x, i) => (
          <button key={x.key} role="radio" aria-checked={i === view} className={i === view ? styles.on : undefined} onClick={() => setView(i)}>{x.label}</button>
        ))}
      </div>
      <p className={styles.hint}>{v.better === "up" ? "Higher is better." : "Lower is better."}</p>
      <ul className={styles.list}>
        {rows.map(({ k, ci }) => (
          <li key={k} className={`${styles.row} ${styles[tone(k)]}`}>
            <div><div className={styles.name}>{names[k]}</div><div className={styles.what}>{what[k]}</div></div>
            <div className={styles.cell} aria-label={`${names[k]}: ${v.fmt(ci.mean)}`}>
              <span className={styles.bar} style={{ width: `${(100 * (ci.mean ?? 0)) / max}%` }} />
              {ci.lo != null && ci.hi != null && <span className={styles.ci} style={{ left: `${(100 * ci.lo) / max}%`, width: `${(100 * (ci.hi - ci.lo)) / max}%` }} />}
            </div>
            <span className={`${styles.val} num`}>{v.fmt(ci.mean)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
