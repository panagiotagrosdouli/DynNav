"""Verify native C01 reports against retained per-query costs and expansions."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

MODES = ('manhattan', 'raw', 'tie')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(report_path, reference_path, checkpoint_dir):
    report = json.loads(report_path.read_text())
    with reference_path.open(newline='') as stream:
        reference = list(csv.DictReader(stream))
    require(len(reference) == 96, 'expected 96 reference queries')
    require(len(report['folds']) == 2, 'expected two folds')
    require(report['physical_trials'] == 0, 'not a physical experiment')
    result = []
    for i, fold in enumerate(report['folds']):
        rows = [r for r in reference if int(r['fold']) == i]
        require(len(rows) == len(fold['trials']) == 48, 'query count mismatch')
        require(fold['training_rows'] == 1280, 'training count mismatch')
        require(len(fold['loss']) == 20 and all(math.isfinite(x) for x in fold['loss']), 'invalid loss')
        digest = hashlib.sha256((checkpoint_dir / f'fold{i}.pt').read_bytes()).hexdigest()
        require(digest == fold['checkpoint_sha256'], 'checkpoint digest mismatch')
        suboptimal = dict.fromkeys(MODES, 0)
        seen = set()
        for trial, row in zip(fold['trials'], rows, strict=False):
            for k in ('start', 'goal', 'oracle'):
                require(trial[k] == int(row[k]), f'fold {i}: {k} mismatch')
            pair = (trial['start'], trial['goal'])
            require(pair not in seen and trial['oracle'] > 0, 'invalid query')
            seen.add(pair)
            for mode in MODES:
                measured = trial[mode]
                for key in ('cost', 'expansions'):
                    require(measured[key] == int(row[f'{mode}_{key}']), f'fold {i}: {mode} {key} mismatch')
                require(measured['cost'] >= trial['oracle'] and measured['expansions'] > 0, 'invalid search result')
                require(math.isfinite(measured['ms']) and measured['ms'] >= 0, 'invalid timing')
                suboptimal[mode] += measured['cost'] != trial['oracle']
        require(suboptimal['manhattan'] == suboptimal['tie'] == 0, 'optimality violation')
        result.append({'fold': i, 'queries': len(rows), 'suboptimal': suboptimal, 'checkpoint_sha256': digest})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--checkpoints', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.report, args.reference, args.checkpoints), indent=2))


if __name__ == '__main__':
    main()
