# C06 — Authentic MiR100 received-signal cross-day comparison

[Ελληνικά](REAL_MIR100_RSSI_PROTOCOL_GR.md)

Source: Pettorru et al., *A multimodal RSSI-based dataset for indoor navigation in interference-prone environments*, DOI [10.1016/j.future.2026.108634](https://doi.org/10.1016/j.future.2026.108634), [original repository](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset/tree/561d4a80b710c77be59cc779a7fe53233394093e). Original CSV byte lengths, Git blob hashes and SHA-256 are frozen in the retained report. No original data redistribution; a raw-data license was not established in the source repository.

Method: fit per-radio, per-anchor median and per-anchor 1 m XY cell median on June 26 only. Require five fit packets per cell; otherwise fall back to anchor median, or global median for a new anchor. Evaluate both predictors on July 5 packets. Preserve the accounting of all raw rows; for this exploratory analysis accept only finite RSSI in [-150,0] dBm. The 425 +17 and one +9 dBm entries were observed in the original WiFi files, not converted; their meaning needs clarification. Report MAE, RMSE, spatial support, and observed counts below -75 dBm by trajectory; this threshold is descriptive, not a radio service requirement. No packet denominator, no calibrated reliability, no independent site or energy measurements. No confidence intervals claiming packet independence. The first calculation ran directly over four exact ASCII contents retrieved via GitHub API; the independent Python implementation is provided for reproducibility. No simulated data used.

```bash
python contributions/06_energy_connectivity/experiments/eval_real_mir100_rssi.py --download --data-dir /tmp/c06-mir100-source --output results/c06_real_rssi/report.json
```

The Python rerun checks raw hashes and exact aggregate accounting against the retained first calculation; numerical differences fail CI. Results remain exploratory pending independent execution. Electrical telemetry acquisition remains tracked in #291; unrelated platform measurements cannot be treated as simultaneous observations.
