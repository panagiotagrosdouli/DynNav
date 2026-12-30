import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";

import contributions from "../../../data/contributions.json";
import authenticStatus from "../../../data/authentic-contributions.json";
import audit from "../../../data/recorded-evidence.json";
import { ReplicatedStudyPanel } from "../../../components/replicated-study-panel";
import { RecordedEvidencePanel } from "../../../components/recorded-evidence-panel";

const repo = "https://github.com/panagiotagrosdouli/DynNav";

type Contribution = (typeof contributions)[number];

export function generateStaticParams() {
  return audit.tracks.map(({ id }) => ({ id }));
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const item = contributions.find((entry) => entry.id === id);
  if (!item) {
    const track = audit.tracks.find(row => row.id === id);
    return { title: track ? `${id} — Recorded-data evidence` : "Contribution not found" };
  }
  return {
    title: `${item.id} — ${item.title}`,
    description: item.experiment.hypothesis,
    alternates: { canonical: `/contributions/${item.id}` },
  };
}

export default async function ContributionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const item = contributions.find((entry) => entry.id === id) as Contribution | undefined;
  if (!item) {
    if (id !== "C00" && id !== "C27") notFound();
    return (
      <main className="detail-page">
        <nav className="topbar"><Link className="wordmark" href="/#contributions">DynNav</Link></nav>
        <article className="detail-content">
          <h1>{id === "C00" ? "C00 — History-conditioned planning" : "C27 — Recoverability Theory"}</h1>
          <p>Research track outside the C01–C26 controlled smoke registry.</p>
          <RecordedEvidencePanel id={id} />
          <Link href="/#contributions">Back to contributions</Link>
        </article>
      </main>
    );
  }

  const experiment = item.experiment;
  const authentic = authenticStatus.contributions.find((entry) => entry.id === item.id);
  const command = [
    "python",
    experiment.runner,
    ...experiment.smoke_arguments,
    experiment.output_argument,
    `results/contribution_suite/artifacts/${experiment.artifact}`,
  ].join(" ");
  const sourceHref = item.source
    ? `${repo}/tree/main/${item.source}`
    : null;
  const rendererHref = item.renderer ? `${repo}/blob/main/${item.renderer}` : null;

  return (
    <main className="detail-page">
      <nav className="topbar" aria-label="Contribution navigation">
        <Link className="wordmark" href="/#contributions"><span className="mark" aria-hidden="true">D</span><span>DynNav</span></Link>
        <Link className="nav-cta" href="/#contributions">All contributions</Link>
      </nav>
      <article className="detail-content">
        <p className="eyebrow"><span /> {item.id} · {item.category.replaceAll("_", " ")}</p>
        <h1>{item.title}</h1>
        <p className="detail-lede">{experiment.hypothesis}</p>
        <div className="detail-status">
          <span><strong>Maturity</strong>{item.maturity}</span>
          <span><strong>Experiment evidence type</strong>{experiment.evidence_level}</span>
          <span><strong>Experiment ID</strong><code>{experiment.experiment_id}</code></span>
        </div>

        <ReplicatedStudyPanel id={id} />
        <RecordedEvidencePanel id={id} />
        {authentic && (
          <section className="detail-panel">
            <h2>Authentic-data status / Πραγματικά δεδομένα</h2>
            <p><strong>{authentic.title_en} — earlier snapshot {authenticStatus.snapshot}</strong></p>
            <p>{authentic.purpose_en}</p>
            <p>{authentic.evidence_en}</p>
            <p><strong>Next scientific gate:</strong> {authentic.next_en}</p>
            <div lang="el">
              <h3>{authentic.title_gr}</h3>
              <p>{authentic.purpose_gr}</p>
              <p>{authentic.evidence_gr}</p>
              <p><strong>Επόμενο βήμα:</strong> {authentic.next_gr}</p>
            </div>
            <ul className="resource-links">
              <li><a href={`${repo}/blob/main/${item.directory}/README_GR.md`}>Ελληνικό README ↗</a></li>
              {authentic.run && <li><a href={`${repo}/actions/runs/${authentic.run}`}>Recorded workflow ↗</a></li>}
              {authentic.evidence_path && <li><a href={`${repo}/blob/main/${authentic.evidence_path}`}>Retained evidence ↗</a></li>}
              <li><a href={`${repo}/blob/main/docs/AUTHENTIC_CONTRIBUTION_INDEX.md`}>All authentic-data research tracks ↗</a></li>
            </ul>
          </section>
        )}

        <section className="detail-panel">
          <h2>Registered experiment</h2>
          <p>The command below is the repository's controlled smoke configuration. It does not imply a real-robot or external-dataset result.</p>
          <pre><code>{command}</code></pre>
          <dl>
            <div><dt>Baselines</dt><dd>{experiment.baselines.join(", ")}</dd></div>
            <div><dt>Reported metrics</dt><dd>{experiment.primary_metrics.join(", ")}</dd></div>
            <div><dt>Optional dependencies</dt><dd>{experiment.optional_dependencies.length ? experiment.optional_dependencies.join(", ") : "None"}</dd></div>
            <div><dt>Output filename</dt><dd><code>{experiment.artifact}</code></dd></div>
          </dl>
        </section>

        <section className="detail-panel limitation-panel">
          <h2>Known limitation</h2>
          <p>{experiment.limitation}</p>
        </section>

        <section className="detail-panel">
          <h2>Repository resources</h2>
          <ul className="resource-links">
            <li><a href={`${repo}/blob/main/${item.readme}`}>Research README ↗</a></li>
            {sourceHref && <li><a href={sourceHref}>Contribution code directory ↗</a></li>}
            {rendererHref && <li><a href={rendererHref}>Dashboard renderer ↗</a></li>}
            <li><a href={`${repo}/blob/main/${experiment.runner}`}>Experiment runner ↗</a></li>
            <li><a href={`${repo}/${item.tests.endsWith(".py") ? "blob" : "tree"}/main/${item.tests}`}>{item.tests.startsWith("tests/") ? "Shared C01–C26 suite test" : "Contribution-specific tests"} ↗</a></li>
            {item.existing_results && <li><a href={`${repo}/tree/main/${item.existing_results}`}>Checked-in result files (historical files; provenance varies) ↗</a></li>}
            <li><a href={`${repo}/actions/workflows/contribution-experiments.yml`}>Latest C01–C26 workflow runs ↗</a></li>
            <li><a href={`${repo}/blob/main/configs/contributions/experiments.yaml`}>Canonical experiment registry ↗</a></li>
          </ul>
        </section>
        <p className="detail-boundary">The experiment registry classifies this smoke run as <strong>{experiment.evidence_level}</strong>. Consult the linked README and workflow artifact before citing results. Registry status and the existence of output folders are not scientific validation by themselves.</p>
      </article>
      <footer><span>DynNav · evidence boundaries are part of the research record</span><Link href="/#contributions">Back to the contribution explorer</Link></footer>
    </main>
  );
}
