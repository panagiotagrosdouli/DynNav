"""Audit native full replay; numerical agreement is not scientific validation."""
import argparse
import hashlib
import json
import math
from pathlib import Path

METHODS = ['fixed', 'log_linear', 'additive', 'mc_dropout']
LEVELS = ('0.9', '0.95', '0.99')
COUNTS = {1: [1471, 1484, 1481, 1433, 1482], 3: [484, 492, 491, 470, 491]}
COLUMNS = ['q_pooled', 'q_group_1', 'q_group_2', 'covered_pooled',
           'mean_radius_pooled_m', 'covered_max', 'mean_radius_max_m']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(report, classical, manifest, directory):
    require(report['methods'] == METHODS and report['metric_columns'] == COLUMNS, 'Schema mismatch')
    require(report['source_commit'] == classical['source_commit'] == manifest['source_commit'], 'Source commit mismatch')
    require(report['source_git_blobs'] == [s['git_blob'] for s in manifest['source_files']], 'Pinned blob mismatch')
    require(len(report['source_git_blobs']) == 10 and len(set(report['source_git_blobs'])) == 10,
            'Expected ten distinct blob IDs')
    require(classical['git_blob_sha1_verified'] == 10, 'Classical source verification missing')
    require([r['horizon_s'] for r in report['results']] == [1, 3], 'Horizon mismatch')
    require([r['horizon_s'] for r in classical['results']] == [1, 3], 'Classical horizon mismatch')
    summaries = []
    for native, reference in zip(report['results'], classical['results'], strict=False):
        h = native['horizon_s']; counts = COUNTS[h]
        require(native['robot_windows'] == reference['robot_windows'] == counts, 'Window counts mismatch')
        require([f['test_robot'] for f in native['folds']] == list(range(1, 6)), 'Fold IDs mismatch')
        for f in native['folds']:
            i = f['test_robot'] - 1; ci = [(i+1)%5, (i+2)%5]; ti = [(i+3)%5, (i+4)%5]
            require(f['cal_robots'] == [j+1 for j in ci] and f['train_robots'] == [j+1 for j in ti], 'Split mismatch')
            require(f['n_cal'] == [counts[j] for j in ci] and f['n_train'] == sum(counts[j] for j in ti)
                    and f['n_test'] == counts[i] and f['seed'] == 2026+10*h+i, 'Fold counts/seed mismatch')
            path = directory / f'h{h}_robot{i+1}.pt'
            require(hashlib.sha256(path.read_bytes()).hexdigest() == f['checkpoint_sha256'], 'Checkpoint hash mismatch')
            require(set(f['levels']) == set(LEVELS), 'Coverage levels mismatch')
            for level in LEVELS:
                rows = f['levels'][level]; require(len(rows) == len(METHODS), 'Method count mismatch')
                for row in rows:
                    require(len(row) == len(COLUMNS) and all(type(x) in (int,float) and math.isfinite(x) for x in row), 'Invalid metrics')
                    q, q1, q2, cp, rp, cm, rm = row
                    require(q <= max(q1,q2) and type(cp) is int and type(cm) is int and 0 <= cp <= cm <= counts[i]
                            and 0 <= rp <= rm, 'Invalid max-group domination or counts')
        ref = {r[0]: r[1:] for r in reference['summary']}
        require(len(ref) == len(reference['summary']) == 12, 'Classical summary keys mismatch')
        for level in LEVELS:
            for m, method in enumerate(METHODS):
                rows = [f['levels'][level][m] for f in native['folds']]
                for mode, c, r in [('pooled',3,4), ('max_group',5,6)]:
                    coverage = sum(row[c] for row in rows)/sum(counts)
                    worst = min(row[c]/n for row,n in zip(rows,counts, strict=False))
                    radius = 100*sum(row[r]*n for row,n in zip(rows,counts, strict=False))/sum(counts)
                    entry = dict(horizon_s=h, level=float(level), method=method, mode=mode,
                                 coverage=coverage, worst_robot_coverage=worst, mean_radius_cm=radius,
                                 empirical_worst_target_met=worst >= float(level))
                    if method in METHODS[:2]:
                        expected = ref[f'{method}_{mode}_{level}']
                        # Coverage summaries must agree to numerical roundoff; radius allows 1e-5 cm.
                        entry['classical_summary_parity'] = (abs(coverage-expected[0]) <= 1e-12 and
                            abs(worst-expected[1]) <= 1e-12 and abs(radius-expected[2]) <= 1e-5)
                    summaries.append(entry)
    return summaries


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--repeat', type=Path, required=True)
    p.add_argument('--classical', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    require(a.run.resolve() != a.repeat.resolve(), 'Independent output directories required')
    reference = json.loads(a.classical.read_text())
    first = json.loads((a.run/'report.json').read_text()); second = json.loads((a.repeat/'report.json').read_text())
    manifest = json.loads(a.manifest.read_text())
    summaries = audit(first, reference, manifest, a.run); audit(second, reference, manifest, a.repeat)
    parity = all(s.get('classical_summary_parity', True) for s in summaries)
    repeat = first == second
    result = dict(classical_summary_parity=parity, exact_report_repeat=repeat, summaries=summaries,
                  limitations='Aggregate parity only; no classical per-fold reference. Exact repeat is software reproducibility, not independent scientific evidence. No claim of exchangeability, conditional coverage, or stage completion.')
    a.out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    if not (parity and repeat):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
