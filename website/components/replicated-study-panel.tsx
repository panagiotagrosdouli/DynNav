import followup from "../data/followup-study.json";
import study from "../data/replicated-study.json";

const repo = "https://github.com/panagiotagrosdouli/DynNav";

export function ReplicatedStudyPanel({ id }: { id: string }) {
  const row = study.results[id as keyof typeof study.results];
  if (!row) return null;
  const later = followup[id as keyof typeof followup];
  return (
    <section className="detail-panel" aria-label="Replicated simulation study">
      <h2>Replicated simulation test: {row.verdict}</h2>
      <p>{row.hypothesis}</p>
      <p lang="el">{row.hypothesis_gr} <strong>Αποτέλεσμα: {row.verdict_gr}.</strong></p>
      <dl>
        <div><dt>Metric ({row.better} is better)</dt><dd>{row.metric}</dd></div>
        <div><dt>Method</dt><dd>{row.method_value}</dd></div>
        <div><dt>Baseline ({row.baseline})</dt><dd>{row.baseline_value}</dd></div>
        <div><dt>Difference [95% interval]</dt><dd>{row.difference}</dd></div>
        <div><dt>p-value, corrected for 26 tests</dt><dd>{row.p_holm}</dd></div>
        <div><dt>Paired units</dt><dd>{row.units}</dd></div>
      </dl>
      {row.probe === "mechanism" && <p>The method uses information that this test scores, so a gain is expected; only its size and cost are informative.</p>}
      {later && <>
        <h3>Follow-up with a new idea</h3>
        <p>{later.en}</p>
        <p lang="el">{later.gr}</p>
        <p><a href={`${repo}/blob/main/research_experiments/followup/README.md`}>Follow-up method and limits ↗</a></p>
      </>}
      <p>Simulation only; no physical robot trials.</p>
      <ul className="resource-links">
        <li><a href={`${repo}/blob/main/results/replicated_c01_c26/RESULTS.md`}>All results ↗</a></li>
        <li><a href={`${repo}/blob/main/research_experiments/replicated/README.md`}>Protocol and limits ↗</a></li>
      </ul>
    </section>
  );
}
