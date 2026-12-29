"""Frozen Dataset1 checkpoint evaluation on Dataset2/3; no fitting on holdouts."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

METHODS = ('fixed', 'log_linear', 'additive', 'mc_dropout')
LEVELS = ('0.9', '0.95', '0.99')


def frozen_predictions(checkpoint, rows):
    rows = np.asarray(rows, dtype=np.float64)
    if rows.ndim != 2 or rows.shape[1] != 2 or not len(rows) or not np.isfinite(rows).all() or (rows < 0).any():
        raise ValueError('Invalid feature rows')
    model = nn.Sequential(nn.Linear(2, 64), nn.ReLU(), nn.Dropout(.1), nn.Linear(64, 64), nn.ReLU(), nn.Dropout(.1), nn.Linear(64, 1))
    model.load_state_dict(checkpoint['model_state_dict'])
    x = torch.tensor((rows - np.asarray(checkpoint['center'])) / np.asarray(checkpoint['scale']), dtype=torch.float32)
    torch.manual_seed(checkpoint['seed'] + 2000)
    model.train()
    with torch.no_grad():
        pp = torch.stack([model(x).flatten() for _ in range(32)])
    ys = checkpoint['target_scale']
    mean = np.maximum(0, pp.mean(0).numpy() * ys)
    spread = np.maximum(pp.std(0, unbiased=False).numpy() * ys, .001)
    raw = np.column_stack((rows, rows[:, 0] * rows[:, 1]))
    feat = np.column_stack((np.ones(len(rows)), np.clip((raw - checkpoint['log_mu']) / checkpoint['log_sd'], -5, 5)))
    sig = np.exp(np.clip(feat @ np.asarray(checkpoint['log_beta']), -7, 2))
    if not all(np.isfinite(a).all() for a in (mean, spread, sig)):
        raise ValueError('Nonfinite frozen prediction')
    return mean, spread, sig


def score(rows, checkpoint, fold):
    rows = np.asarray(rows, dtype=np.float64)
    if rows.ndim != 2 or rows.shape[1] != 3 or not len(rows) or not np.isfinite(rows).all() or (rows < 0).any():
        raise ValueError('Invalid held-out rows')
    if checkpoint['seed'] != fold['seed']:
        raise ValueError('Checkpoint/fold seed mismatch')
    mean, spread, sig = frozen_predictions(checkpoint, rows[:, :2])
    error = rows[:, 2]
    specs = [(0, 1), (0, sig), (mean, 1), (mean, spread)]
    results = []
    for level in LEVELS:
        if len(fold['levels'][level]) != len(METHODS):
            raise ValueError('Method count mismatch')
        for method, (loc, scale), values in zip(METHODS, specs, fold['levels'][level], strict=False):
            pooled, g1, g2 = values[:3]
            if not np.isfinite([pooled, g1, g2]).all() or pooled > max(g1, g2):
                raise ValueError('Invalid frozen calibration quantiles')
            for mode, q in [('pooled', pooled), ('max_group', max(g1, g2))]:
                bound = np.broadcast_to(np.maximum(0, loc + q * scale), error.shape)
                if not np.isfinite(bound).all():
                    raise ValueError('Nonfinite bound')
                covered = int(np.sum(error <= bound))
                results.append(dict(level=float(level), method=method, mode=mode, n=len(error), covered=covered,
                                    coverage=covered / len(error), mean_radius_m=float(bound.mean()),
                                    descriptive_target_met=covered / len(error) >= float(level)))
    return results


def main():
    from eval_mrclam_neural_pilot import windows
    from eval_mrclam_pytorch_drift import load_source
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--data-root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--download', action='store_true')
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    a.out.mkdir(parents=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    here = Path(__file__).resolve().parent
    protocol = json.loads((here.parent / 'results/c02_external_session_protocol_2026-12-13.json').read_text())
    report_bytes = (a.run / 'report.json').read_bytes()
    report = json.loads(report_bytes)
    if report['methods'] != list(METHODS) or [r['horizon_s'] for r in report['results']] != [1, 3]:
        raise ValueError('Training report schema mismatch')
    mirror = protocol['mirrors'][0]
    manifest = dict(source_repo=mirror['repo'], source_commit=mirror['commit'])
    records, timings, verified = [], [], []
    for session in (2, 3):
        for robot in range(1, 6):
            sources = [s for s in protocol['sources'] if s['session'] == session and s['robot'] == robot]
            if [s['type'] for s in sources] != ['Groundtruth', 'Odometry']:
                raise ValueError('Source pair mismatch')
            g, o = (load_source(a.data_root, dict(s, path=s['paths'][0]), manifest, a.download) for s in sources)
            verified.extend(s['git_blob'] for s in sources)
            for result in report['results']:
                h = result['horizon_s']
                fold = result['folds'][robot - 1]
                if fold['test_robot'] != robot:
                    raise ValueError('Wrong frozen fold')
                path = a.run / f'h{h}_robot{robot}.pt'
                if hashlib.sha256(path.read_bytes()).hexdigest() != fold['checkpoint_sha256']:
                    raise ValueError('Checkpoint hash mismatch')
                ck = torch.load(path, map_location='cpu', weights_only=True)
                rows = windows(g, o, h)
                t = time.perf_counter()
                metrics = score(rows, ck, fold)
                timings.append(dict(session=session, robot=robot, horizon_s=h, n=len(rows), batch_score_s=time.perf_counter() - t))
                records.extend(dict(session=session, robot=robot, horizon_s=h, **m) for m in metrics)
        subprocess.run(['node', str(here / 'replay_c02_external.mjs'), str(a.data_root), str(session), str(a.out / f'classical_session{session}.json')], check=True)
    if len(verified) != 20 or len(set(verified)) != 20:
        raise ValueError('External source count mismatch')
    summary = []
    for session in (2, 3):
        for h in (1, 3):
            for level in map(float, LEVELS):
                for method in METHODS:
                    for mode in ('pooled', 'max_group'):
                        group = [r for r in records if (r['session'], r['horizon_s'], r['level'], r['method'], r['mode']) == (session, h, level, method, mode)]
                        if len(group) != 5:
                            raise ValueError('Missing robot group')
                        n = sum(r['n'] for r in group)
                        worst = min(r['coverage'] for r in group)
                        summary.append(dict(session=session, horizon_s=h, level=level, method=method, mode=mode, n=n,
                                            coverage=sum(r['covered'] for r in group) / n, worst_robot_coverage=worst,
                                            mean_radius_m=sum(r['n'] * r['mean_radius_m'] for r in group) / n,
                                            descriptive_target_met=worst >= level))
    evidence = dict(training_report_sha256=hashlib.sha256(report_bytes).hexdigest(), source_commit=mirror['commit'], verified_blobs=verified,
                    torch=torch.__version__, numpy=np.__version__, records=records, summary=summary, timings=timings,
                    limitations='Same-site mirror sessions, dependent windows, oracle initial reference. Batch scoring time includes model load into memory and scoring, not online inference or ROS2. No retuning, independent-site, physical safety or conditional coverage claim.')
    (a.out / 'native_external.json').write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
