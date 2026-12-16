import Link from "next/link";
import { notFound } from "next/navigation";
import audit from "../../../data/recorded-evidence.json";

const repo = "https://github.com/panagiotagrosdouli/DynNav";
export function generateStaticParams() {
  return audit.tracks.map(({id}) => ({id}));
}
export default async function EvidenceDetail({params}:{params:Promise<{id:string}>}) {
  const {id} = await params;
  const track = audit.tracks.find(row => row.id === id);
  if (!track) notFound();
  return (
    <main style={{maxWidth:800,margin:"auto",padding:"clamp(16px,4vw,48px)",lineHeight:1.6}}>
      <Link href="/evidence">← All recorded evidence</Link>
      <h1>{track.id} — {track.dataset}</h1>
      <p>Historical audit · {audit.date}. Not live status.</p>
      <h2>Evaluation scope</h2><p>{track.scope}</p>
      <h2>Recorded execution</h2><p>{track.execution}</p>
      <p>Physical DynNav trials in audit: {track.physical_dynnav_trials}</p>
      <p>Full real-world validation: {track.full_real_world_validation ? "Recorded as established" : "Not established"}</p>
      <h2>Remaining scientific gate</h2><p>{track.remaining_gate}</p>
      <ul>
        <li><a href={`${repo}/actions/runs/${track.run_id}`}>Historical workflow run</a></li>
        <li><a href={`${repo}/blob/main/${track.retained_report}`}>Retained report</a></li>
        <li><a href={`${repo}/blob/main/docs/audits/REAL_DATA_REPLAY_2026-12-15.json`}>Source audit</a></li>
      </ul>
    </main>
  );
}
