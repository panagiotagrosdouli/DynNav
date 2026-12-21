import Link from "next/link";

export default function HomePage() {
  return (
    <main
      style={{
        minHeight: "100vh",
        padding: "clamp(16px, 5vw, 64px)",
        fontFamily: "Arial, sans-serif",
        background: "#0f172a",
        color: "white"
      }}
    >
      <h1
        style={{
          fontSize: "3rem",
          fontWeight: "bold",
          marginBottom: "1rem"
        }}
      >
        DynNav
      </h1>

      <h2
        style={{
          fontSize: "1.5rem",
          marginBottom: "2rem",
          color: "#cbd5e1"
        }}
      >
        Dynamic Navigation & Re-routing in Unknown Environments
      </h2>

      <p
        style={{
          maxWidth: "800px",
          lineHeight: "1.8",
          fontSize: "1.1rem"
        }}
      >
        DynNav is an intelligent path-planning and navigation framework
        designed for dynamic and unknown environments. The system combines
        graph-based planning, obstacle detection and real-time route
        reconfiguration to study autonomous navigation performance. The browser demo implements only classical A*, not the full research planner.
      </p>

      <div
        style={{
          marginTop: "3rem",
          display: "flex",
          gap: "1rem",
          flexWrap: "wrap"
        }}
      >
        <a
          href="https://github.com/panagiotagrosdouli/DynNav"
          target="_blank"
          rel="noopener noreferrer"
          style={{
            padding: "12px 24px",
            background: "#2563eb",
            color: "white",
            textDecoration: "none",
            borderRadius: "8px"
          }}
        >
          GitHub Repository
        </a>

        <a
          href="/simulation"
          style={{
            padding: "12px 24px",
            background: "#16a34a",
            color: "white",
            textDecoration: "none",
            borderRadius: "8px"
          }}
        >
          Synthetic A* Demo
        </a>
        <Link href="/evidence" style={{padding:"12px 24px",background:"#475569",color:"white",borderRadius:8}}>Recorded evidence C00–C27</Link>
      </div>
      <p>Browser simulation and recorded-data audits are separate evidence tiers; neither implies physical robot validation.</p>
    </main>
  );
}
