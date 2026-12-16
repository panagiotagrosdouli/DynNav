import audit from "../data/recorded-evidence.json";

const repo = "https://github.com/panagiotagrosdouli/DynNav";

export function RecordedEvidencePanel({ id }: { id: string }) {
  const track = audit.tracks.find((row) => row.id === id);
  if (!track) return null;
  return (
    <section className="detail-panel" aria-label="Recorded evidence">
      <h2>Recorded-data evidence · {audit.date}</h2>
      <p>Historical audit, not a live workflow status or a new experiment.</p>
      <dl>
        <div><dt>Dataset</dt><dd>{track.dataset}</dd></div>
        <div><dt>Evaluation scope</dt><dd>{track.scope}</dd></div>
        <div><dt>Recorded execution status</dt><dd>{track.execution}</dd></div>
        <div><dt>Physical DynNav trials in audit</dt><dd>{track.physical_dynnav_trials}</dd></div>
        <div><dt>Full real-world validation</dt><dd>{track.full_real_world_validation ? "Recorded as established" : "Not established"}</dd></div>
      </dl>
      <p><strong>Remaining scientific gate:</strong> {track.remaining_gate}</p>
      <ul className="resource-links">
        <li><a href={`${repo}/actions/runs/${track.run_id}`}>Historical workflow run ↗</a></li>
        <li><a href={`${repo}/blob/main/${track.retained_report}`}>Retained report ↗</a></li>
        <li><a href={`${repo}/blob/main/docs/audits/REAL_DATA_REPLAY_2026-12-15.json`}>Source audit ↗</a></li>
      </ul>
    </section>
  );
}
