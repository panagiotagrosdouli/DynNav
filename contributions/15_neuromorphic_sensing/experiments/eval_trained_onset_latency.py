"""Trained event detector versus a tuned frame detector on obstacle onset (C15).

A textured scene is rendered every millisecond. An obstacle enters from one side
at a random time. The event sensor sees every millisecond; the frame camera sees
the same scene every 33 ms with a random phase. Both detectors get their
thresholds from the same training sequences and the same false-alarm limit, and
are scored once on disjoint test sequences.

This models the sampling difference between two idealised sensors. It is not a
measurement of a physical event camera, its transport delay or inference time.

    python contributions/15_neuromorphic_sensing/experiments/eval_trained_onset_latency.py --out-dir results/c15
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from neuromorphic_sensing import (  # noqa: E402
    DVSSimulator,
    DVSSimulatorConfig,
    SNNObstacleDetector,
    event_to_time_surface,
)

SIZE, GRID, DURATION_MS, FRAME_PERIOD_MS, WINDOW_MS = 64, 4, 160, 33, 4
CELL = SIZE // GRID
SPEEDS = {"slow": 0.3, "medium": 0.6, "fast": 1.0}  # pixels per millisecond
FALSE_ALARM_LIMIT = 0.02  # share of obstacle-free training sequences that may alarm


@dataclass(frozen=True)
class Scene:
    seed: int
    speed: float
    contrast: float  # signed brightness step of the obstacle; 0 means no obstacle
    onset_ms: int
    row: int
    height: int

    def frames(self) -> np.ndarray:
        """Noisy scene at 1 ms steps, before any sensor model."""
        rng = np.random.default_rng([self.seed, 1])
        background = np.repeat(np.repeat(rng.uniform(0.35, 0.5, (8, 8)), 8, 0), 8, 1)
        flicker = 0.03 * np.sin(2 * np.pi * (np.arange(DURATION_MS) / 20 + rng.uniform()))
        movie = background[None] * (1 + flicker[:, None, None])
        if self.contrast:
            for t in range(self.onset_ms, DURATION_MS):
                front = 1 + int((t - self.onset_ms) * self.speed)
                left, right = max(0, front - self.height), min(SIZE, front)
                movie[t, self.row:self.row + self.height, left:right] += self.contrast
        return np.clip(movie, 0.02, 1.0)


def make_scenes(split: int, count: int) -> list[Scene]:
    rng = np.random.default_rng([2026, split])
    scenes = []
    for i in range(count):
        height = int(rng.integers(8, 15))
        contrast = float(rng.choice([-1, 1]) * rng.uniform(0.03, 0.3)) if i % 2 else 0.0
        scenes.append(Scene(split * 1_000_000 + i, list(SPEEDS.values())[(i // 2) % 3], contrast,
                            int(rng.integers(30, 90)), int(rng.integers(0, SIZE - height)), height))
    return scenes


def event_windows(scene: Scene):
    """Yield (end time in ms, time surface) from an event stream with sensor noise."""
    sensor = DVSSimulator(DVSSimulatorConfig(SIZE, SIZE, 0.12, 0.12, noise_rate=0.003, seed=scene.seed))
    recent: list[list] = []
    for t, frame in enumerate(scene.frames()):
        recent = [*recent[-(WINDOW_MS - 1):], sensor.process_frame(frame, dt_us=1000.0)]
        if t + 1 >= WINDOW_MS:
            yield t, event_to_time_surface([e for block in recent for e in block], SIZE, SIZE, tau_us=5000.0)


def cell_energy(surface: np.ndarray) -> np.ndarray:
    return surface.reshape(GRID, CELL, GRID, CELL, 2).mean((1, 3)).reshape(-1, 2)


def camera_scores(scene: Scene):
    """Largest per-cell change against the first frame, at the camera's own times."""
    rng = np.random.default_rng([scene.seed, 2])
    movie = scene.frames()
    times = np.arange(int(rng.integers(0, FRAME_PERIOD_MS)), DURATION_MS, FRAME_PERIOD_MS)
    shots = movie[times] + rng.normal(0, 0.01, (len(times), SIZE, SIZE))
    change = np.abs(shots - shots[0]).reshape(len(times), GRID, CELL, GRID, CELL).mean((2, 4))
    return times, change.reshape(len(times), -1).max(1)


def train_readout(scenes: list[Scene]) -> tuple[np.ndarray, float]:
    """Logistic regression on cell energies, then a bias set by the alarm limit."""
    features, labels, empty_maxima = [], [], []
    for scene in scenes:
        for t, surface in event_windows(scene):
            energy = cell_energy(surface)
            if not scene.contrast:
                features.append(energy[::5])
                labels.append(np.zeros(len(energy[::5])))
            elif t >= scene.onset_ms + WINDOW_MS:
                front = (t - scene.onset_ms) * scene.speed
                if front < SIZE:
                    cell = (scene.row + scene.height // 2) // CELL * GRID + int(front) // CELL
                    features.append(energy[cell:cell + 1])
                    labels.append(np.ones(1))
    x, y = np.concatenate(features), np.concatenate(labels)
    scale = x.std(0) + 1e-9
    z, weight, bias = x / scale, np.zeros(2), 0.0
    balance = np.where(y == 1, 0.5 / y.sum(), 0.5 / (len(y) - y.sum()))
    for _ in range(3000):
        p = 1 / (1 + np.exp(-np.clip(z @ weight + bias, -50, 50)))
        gradient = balance * (p - y)
        weight -= 5.0 * (z.T @ gradient)
        bias -= 5.0 * gradient.sum()
    weight = weight / scale
    for scene in scenes:
        if not scene.contrast:
            empty_maxima.append(max(float((cell_energy(s) @ weight).max()) for _, s in event_windows(scene)))
    return weight, -alarm_threshold(empty_maxima)


def alarm_threshold(maxima: list[float]) -> float:
    """Smallest threshold that keeps training false alarms within the limit."""
    ordered = np.sort(maxima)[::-1]
    return float(ordered[int(FALSE_ALARM_LIMIT * len(ordered))]) + 1e-9


def score(scene: Scene, detections: list[int]) -> dict:
    """Latency counts the 1 ms step in which the evidence was collected."""
    early = [t for t in detections if t < scene.onset_ms] if scene.contrast else detections
    valid = [t for t in detections if t >= scene.onset_ms] if scene.contrast else []
    return {"false_alarm": bool(early), "detected": bool(valid) and not early,
            "latency_ms": float(valid[0] - scene.onset_ms + 1) if valid and not early else None}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--train", type=int, default=200)
    parser.add_argument("--test", type=int, default=600)
    args = parser.parse_args()
    training, testing = make_scenes(1, args.train), make_scenes(2, args.test)

    weight, bias = train_readout(training)
    camera_threshold = alarm_threshold([float(camera_scores(s)[1].max()) for s in training if not s.contrast])
    names = {v: k for k, v in SPEEDS.items()}
    rows = []
    for scene in testing:
        trained, untrained = SNNObstacleDetector(GRID, GRID), SNNObstacleDetector(GRID, GRID)
        trained.load_readout(weight, bias)
        found = {"event_snn_trained": [], "event_snn_untrained": []}
        for t, surface in event_windows(scene):
            for name, detector in (("event_snn_trained", trained), ("event_snn_untrained", untrained)):
                detector.reset()
                if detector.detect(surface).max() > 0:
                    found[name].append(t)
        times, change = camera_scores(scene)
        found["frame_change_tuned"] = [int(t) for t, c in zip(times, change, strict=True) if c > camera_threshold]
        for method, detections in found.items():
            rows.append({"scene": scene.seed, "obstacle": bool(scene.contrast),
                         "contrast": round(abs(scene.contrast), 4), "speed": names[scene.speed],
                         "method": method, **score(scene, detections)})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "c15_trained_onset_trials.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {}
    for method in found:
        mine = [r for r in rows if r["method"] == method]
        present, empty = [r for r in mine if r["obstacle"]], [r for r in mine if not r["obstacle"]]
        summary[method] = {"obstacle_scenes": len(present), "empty_scenes": len(empty),
                           "false_alarm_rate_empty": float(np.mean([r["false_alarm"] for r in empty]))}
        groups = {"all": present, **{s: [r for r in present if r["speed"] == s] for s in SPEEDS},
                  "faint": [r for r in present if r["contrast"] < 0.1],
                  "clear": [r for r in present if r["contrast"] >= 0.1]}
        for speed, group in groups.items():
            latencies = [r["latency_ms"] for r in group if r["latency_ms"] is not None]
            summary[method][speed] = {"detection_rate": float(np.mean([r["detected"] for r in group])),
                                      "median_latency_ms": float(np.median(latencies)) if latencies else None,
                                      "p90_latency_ms": float(np.quantile(latencies, 0.9)) if latencies else None}
    report = {"evidence_level": "synthetic sensor model", "physical_event_camera": False,
              "readout_weights_on_off": weight.tolist(), "readout_bias": bias, "camera_threshold": camera_threshold,
              "false_alarm_limit_training": FALSE_ALARM_LIMIT, "train_scenes": args.train, "methods": summary}
    (args.out_dir / "c15_trained_onset_summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for method, row in summary.items():
        print(f"{method:<20} false alarms={row['false_alarm_rate_empty']:.3f} "
              + "  ".join(f"{s}: det={row[s]['detection_rate']:.2f} lat={row[s]['median_latency_ms']}" for s in groups))


if __name__ == "__main__":
    main()
