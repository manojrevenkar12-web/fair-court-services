import { useState } from "react";
import type { Report } from "../shared/types";
import { useJSON } from "../shared/useJSON";
import { EmptyState, ErrorState, Skeleton } from "../shared/states";
import { pct } from "../shared/format";
import { Dumbbell } from "../features/dumbbell/Dumbbell";
import { Designs } from "../features/designs/Designs";
import { Health } from "../features/health/Health";
import { Integrity } from "../features/integrity/Integrity";
import { Serving } from "../features/serving/Serving";
import { Claims } from "../features/claims/Claims";
import styles from "./App.module.css";

export function App({ url = "./data/report.json" }: { url?: string }) {
  const [state, retry] = useJSON<Report>(url, (d) => !d.dev);
  return (
    <div className={styles.page}>
      <header className={styles.top}>
        <span className={styles.brand}>fair-court-services</span>
        <nav aria-label="Sections">
          <a href="#designs">Designs</a><a href="#integrity">Integrity</a><a href="#health">Model health</a>
          <a href="#serving">Serving</a><a href="#claims">Claims</a>
        </nav>
      </header>
      <main>
        {state.status === "loading" && <Skeleton label="Loading the report" />}
        {state.status === "error" && <ErrorState message={state.message} onRetry={retry} />}
        {state.status === "empty" && <EmptyState title="No results yet">Run <code>fcs dev</code>, then <code>fcs report</code>.</EmptyState>}
        {state.status === "ready" && <Console r={state.data} />}
      </main>
    </div>
  );
}

function Console({ r }: { r: Report }) {
  const [split, setSplit] = useState<"dev" | "heldout">(r.primary);
  const s = (split === "heldout" ? r.heldout : r.dev) ?? r.dev;
  const p = s.paired;
  return (
    <>
      <section className={styles.hero}>
        <div className={styles.heroText}>
          <h1>Fair games keep players.</h1>
          <p className={styles.lede}>
            A simulated online basketball mode, with an answer key for every player's skill and intent. Matching on skill
            instead of rep, and holding suspected cheaters apart until a person reviews them, keeps
            <b className="num"> {pct(p.retention_vs_today.mean, 0).replace("%", "")} more honest players in 100</b> to the end of the season.
          </p>
          {r.heldout && (
            <div className={styles.split} role="radiogroup" aria-label="Which seasons">
              {(["heldout", "dev"] as const).map((k) => (
                <button key={k} role="radio" aria-checked={split === k} className={split === k ? styles.on : undefined} onClick={() => setSplit(k)}>
                  {k === "heldout" ? "Held-out seasons, run once" : "Development seasons"}
                </button>
              ))}
            </div>
          )}
        </div>
        <Dumbbell s={s} />
      </section>

      <section id="designs" className={styles.section}>
        <h2>Seven designs, the same seasons</h2>
        <p className={styles.lead}>Mean over {s.seeds.length} seasons with the 95% interval. Pick what to compare.</p>
        <Designs s={s} names={r.names} what={r.what} />
      </section>

      <section id="integrity" className={styles.section}>
        <h2>Catching cheaters without banning players</h2>
        <p className={styles.lead}>Every ban follows a human review. The trade-off is how long honest players face cheaters against how many honest players are wrongly banned.</p>
        <Integrity s={s} names={r.names} />
      </section>

      <section id="health" className={styles.section}>
        <h2>The model after a patch</h2>
        <p className={styles.lead}>When a patch moves the telemetry, drift is detected, a new model is trained, and it serves only after three days in shadow. The frozen model is the same start, never replaced.</p>
        <Health s={s} names={r.names} />
      </section>

      <section id="serving" className={styles.section}>
        <h2>Serving</h2>
        <Serving s={r.serving} />
      </section>

      <section id="claims" className={styles.section}>
        <h2>Claims written before the held-out run</h2>
        <Claims claims={r.claims} primary={r.primary} />
      </section>
      <footer className={styles.foot}>Simulated players and telemetry, not 2K data. See the README for the limits.</footer>
    </>
  );
}
