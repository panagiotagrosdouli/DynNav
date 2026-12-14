# C15 — Native event stream audit protocol (2026-12-10)

Status: implemented; local synthetic contract tests passed (8 cases). **Native-data replay pending**; the local execution environment could not resolve external dataset hosts. No real-data numerical results are claimed.

## Source and reproducibility

Mueggler et al., *The Event-Camera Dataset and Simulator*, IJRR 2017, DOI [10.1177/0278364917691115](https://doi.org/10.1177/0278364917691115), [official dataset and CC BY-NC-SA 3.0 license](https://rpg.ifi.uzh.ch/davis_data.html). Use only for noncommercial research in accordance with the dataset license. The [GP-COMET research repository](https://github.com/UTS-RI/gp_comet/tree/4eed7684b5d10d3f7e89ad07f5f03e0eec88e08a) describes its sample as a short excerpt from the real poster_6dof recording, DAVIS240C 240 x 180. Pinned archive Git blob: 40b04bc489f653000abfcd49145ef27bb8f953e2 (23,664,752 bytes per upstream Git tree). Workflow verifies the Git blob and records SHA-256 at execution; this is the upstream excerpt, not independently verified against the complete original recording. No raw data are redistributed.

## Frozen exploratory protocol

Read the first at most 200,000 ordered events. Convert decimal seconds to integer microseconds exactly; reject invalid coordinates, polarity, timestamps and nonmonotonic order. Equal timestamps are allowed. Use 10 ms half-open windows anchored at the first event; retain empty bins, and exclude/report the incomplete terminal bin. Maintain last timestamps per pixel/polarity across windows; compute exponentially decayed time surfaces at the bin end with tau=30 ms. Report event counts, ON/OFF balance, duration, median and p95 window counts and mean normalized surface energy. This is a bounded descriptive sample, not a random representative sample.

## Limitations

This source has no independent obstacle onset labels for this study. No semantic detection precision/recall, paired event/frame detection latency, trained SNN, compute/transport latency, collision probability, or physical robot control is evaluated. Timestamp granularity is not sensor reaction latency. The existing time-aligned synthetic benchmark and its negative results remain unchanged. A future paired study needs independently labeled obstacle onset, synchronized acquisition and matched compute budgets. Physical trials: zero.

Run the dedicated C15 native event workflow or execute the script with the pinned archive and expected blob. No test is disabled.
