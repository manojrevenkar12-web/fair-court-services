import type { Serving as S } from "../../shared/types";
import { num } from "../../shared/format";
import styles from "./Serving.module.css";

/** Latency of the two services over HTTP, one request at a time and with 32 in flight. */
export function Serving({ s }: { s: S | null }) {
  if (!s) return <p>No serving benchmark yet. Run <code>fcs serving</code>, then <code>fcs report</code>.</p>;
  const rows = [
    { mode: "One request at a time", x: s.one_at_a_time },
    { mode: "32 requests in flight", x: s.under_load },
  ];
  const max = Math.max(...rows.flatMap((r) => [r.x.lobby.p99_ms, r.x.score.p99_ms]));
  return (
    <div className={styles.wrap}>
      {rows.map(({ mode, x }) => (
        <section key={mode} className={styles.block} aria-label={mode}>
          <h3>{mode} <span className="num">· {Math.round(x.throughput_rps)} requests/s · {x.errors} errors</span></h3>
          {([["lobby", "Lobby split"], ["score", "Integrity score, 20 players"]] as const).map(([k, label]) => (
            <div key={k} className={styles.row}>
              <span>{label}</span>
              <span className={styles.track}>
                <span className={styles.p99} style={{ width: `${(100 * x[k].p99_ms) / max}%` }} />
                <span className={styles.p50} style={{ width: `${(100 * x[k].p50_ms) / max}%` }} />
              </span>
              <span className="num">{num(x[k].p50_ms)} / {num(x[k].p99_ms)} ms</span>
            </div>
          ))}
        </section>
      ))}
      <p className={styles.note}>Darker bar: p50. Lighter bar: p99. {s.note}</p>
    </div>
  );
}
