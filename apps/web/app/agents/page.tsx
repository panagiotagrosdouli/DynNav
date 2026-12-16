import Link from "next/link";

import { operatorUrl } from "../../lib/operator-monitor-url";

export default function AgentMonitorPage() {
  const url = operatorUrl(process.env.NEXT_PUBLIC_DYNNAV_OPERATOR_MONITOR_URL);
  return (
    <main style={{maxWidth: 840, margin: "auto", padding: "clamp(16px, 4vw, 48px)", height: "100dvh", overflowY: "auto", lineHeight: 1.65}}>
      <Link href="/" style={{color: "var(--cyan)"}}>← Research workspace</Link>
      <h1>Agent operations</h1>
      <p>The operational dashboard is a separate authenticated, loopback-only service. This static Research Studio page does not observe worker activity or store runtime credentials.</p>
      {url ? <p><a href={url} target="_blank" rel="noopener noreferrer" style={{color: "var(--cyan)"}}>Open local operator monitor ↗</a></p> : <p role="status">Local operator monitor is not configured for this build.</p>}
      <p>Operator controls remain in the authorized runtime CLI. Availability, model usage and scientific evidence are not inferred from registered roles.</p>
    </main>
  );
}
