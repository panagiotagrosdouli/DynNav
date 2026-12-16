/** Filter historical evidence without changing the source order or records. */
export function filterEvidence(tracks, query = "", review = "all") {
  const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return tracks.filter((track) => {
    const reviewed = track.archive_independently_reviewed_for_this_run === true;
    if (review === "reviewed" && !reviewed) return false;
    if (review === "not-marked" && reviewed) return false;
    const text = [track.id, track.dataset, track.scope, track.remaining_gate]
      .filter((value) => typeof value === "string").join(" ").toLowerCase();
    return terms.every((term) => text.includes(term));
  });
}
