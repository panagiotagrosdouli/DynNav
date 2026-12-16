import Link from "next/link";
import audit from "../../data/recorded-evidence.json";

export default function EvidencePage() {
  return (
    <main style={{maxWidth:1100,margin:"auto",padding:"clamp(16px,4vw,48px)"}}>
      <Link href="/">← DynNav home</Link>
      <h1>Recorded-data evidence C00–C27</h1>
      <p>Historical audit: {audit.date}. Execution status is not a live CI result or a physical validation claim.</p>
      <p>{audit.scope}</p>
      <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(min(100%,280px),1fr))",gap:16}}>
        {audit.tracks.map(track => (
          <article key={track.id} style={{border:"1px solid #94a3b8",padding:16,borderRadius:10}}>
            <h2>{track.id} · {track.dataset}</h2>
            <p>{track.scope}</p>
            <Link href={`/evidence/${track.id}`}>Evidence details →</Link>
          </article>
        ))}
      </div>
    </main>
  );
}
