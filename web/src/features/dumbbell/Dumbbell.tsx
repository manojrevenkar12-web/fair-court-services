import { motion, useReducedMotion } from "framer-motion";
import type { Metric, Split } from "../../shared/types";
import { pct } from "../../shared/format";
import styles from "./Dumbbell.module.css";

const ROWS: { key: Metric; label: string; better: "up" | "down" }[] = [
  { key: "fair_share", label: "Games that are fair", better: "up" },
  { key: "retention", label: "Honest players still playing at season end", better: "up" },
  { key: "smurf_lopsided", label: "Games with a smurf that are lopsided", better: "down" },
  { key: "cheat_exposure", label: "Honest games against a cheater", better: "down" },
];

/** Today against the platform on the four numbers players feel. One orchestrated move on load. */
export function Dumbbell({ s }: { s: Split }) {
  const reduce = useReducedMotion();
  const t = s.designs.today, p = s.designs.platform;
  return (
    <figure className={styles.fig} aria-label="Today's setup against the platform">
      <div className={styles.key} aria-hidden="true"><span><i className={styles.dotToday} />Today's setup</span><span><i className={styles.dotPlatform} />Platform</span></div>
      <ul className={styles.rows}>
        {ROWS.map((r, i) => {
          const a = t[r.key].mean ?? 0, b = p[r.key].mean ?? 0;
          const lo = Math.min(a, b), hi = Math.max(a, b);
          return (
            <li key={r.key} className={styles.row}>
              <span className={styles.label}>{r.label}</span>
              <span className={styles.track}>
                <motion.span className={styles.bar} style={{ left: `${lo * 100}%` }}
                  initial={reduce ? false : { width: 0 }} animate={{ width: `${(hi - lo) * 100}%` }}
                  transition={{ duration: reduce ? 0 : 0.6, delay: reduce ? 0 : 0.2 + i * 0.12, ease: [0.2, 0, 0, 1] }} />
                <span className={styles.dotToday} style={{ left: `${a * 100}%` }} />
                <motion.span className={styles.dotPlatform}
                  initial={reduce ? false : { left: `${a * 100}%` }} animate={{ left: `${b * 100}%` }}
                  transition={{ duration: reduce ? 0 : 0.6, delay: reduce ? 0 : 0.2 + i * 0.12, ease: [0.2, 0, 0, 1] }} />
              </span>
              <span className={`${styles.vals} num`}>{pct(a)} → <b>{pct(b)}</b></span>
            </li>
          );
        })}
      </ul>
    </figure>
  );
}
