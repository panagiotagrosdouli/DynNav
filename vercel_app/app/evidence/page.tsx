"use client";

import Link from "next/link";
import { useState } from "react";
import audit from "../../data/recorded-evidence.json";
import { filterEvidence } from "../../lib/evidence-filter.mjs";

type Track = (typeof audit.tracks)[number];

export default function EvidencePage() {
  const [query, setQuery] = useState("");
  const [review, setReview] = useState("all");
  const visible = filterEvidence(audit.tracks, query, review) as Track[];

  return (
    <main className="evidence-catalogue">
      <Link href="/">← DynNav home</Link>
      <h1>Recorded-data evidence C00–C27</h1>
      <p>Historical audit: {audit.date}. Execution status is not a live CI result or a physical validation claim.</p>
      <p>{audit.scope}</p>
      <div className="evidence-controls" aria-label="Historical evidence filters">
        <label>Search evidence
          <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="ID, dataset, scope or remaining gate" />
        </label>
        <label>Archive review
          <select value={review} onChange={(event) => setReview(event.target.value)}>
            <option value="all">All archive review states</option>
            <option value="reviewed">Independently reviewed for this run</option>
            <option value="not-marked">Not marked as independently reviewed</option>
          </select>
        </label>
        <button type="button" onClick={() => { setQuery(""); setReview("all"); }}>Clear filters</button>
      </div>
      <p role="status">{visible.length} of {audit.tracks.length} contribution records shown</p>
      {visible.length === 0 && <p>No evidence records match these filters.</p>}
      <div className="evidence-grid">
        {visible.map((track) => (
          <article key={track.id}>
            <h2>{track.id} · {track.dataset}</h2>
            <p>{track.scope}</p>
            <p><strong>Historical workflow:</strong> {track.execution}</p>
            <p><strong>Archive review:</strong> {track.archive_independently_reviewed_for_this_run === true ? "Independently reviewed for this run" : "Not marked as independently reviewed"}</p>
            <p><strong>Remaining gate:</strong> {track.remaining_gate}</p>
            <Link href={`/evidence/${track.id}`}>Evidence details →</Link>
          </article>
        ))}
      </div>
      <p>Archive review is not independent experimental reproduction. A contribution record is not necessarily a distinct dataset or workflow.</p>
    </main>
  );
}
