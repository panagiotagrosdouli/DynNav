"""Independent failure-injection contract for Agent 09's local queue reference.
Usage: python verify_orchestrator_reference.py /path/to/orchestrator/runtime.py
All databases and workspaces are disposable; no API, robot, or remote writes.
"""
import argparse
import hashlib
import importlib.util
import math
import tempfile
from pathlib import Path


def verify(module):
    results = []

    def check(name, fn):
        try:
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                q = module.Queue(root / 'queue.sqlite3')
                fn(q, root)
            results.append((name, True, ''))
        except Exception as exc:
            results.append((name, False, f'{type(exc).__name__}: {exc}'))

    def submit(q, key='a', agent='07', scope='qa'):
        q.submit(key, agent, 'sha256', {'text': 'verified input'}, scope=scope)

    def must_reject(fn):
        try:
            fn()
        except ValueError:
            return
        raise AssertionError('invalid input was accepted')

    def lease_case(q, root, value):
        submit(q)
        must_reject(lambda: q.claim(lease=value))
        assert q.snapshot()['tasks'][0]['status'] == 'queued'

    def capacity_case(q, root, value):
        submit(q)
        must_reject(lambda: q.claim(max_workers=value))
        assert q.snapshot()['tasks'][0]['status'] == 'queued'

    def heartbeat_case(q, root, value):
        submit(q)
        t = q.claim()
        must_reject(lambda: q.heartbeat('a', t['token'], 'invalid', lease=value))
        assert q.snapshot()['tasks'][0]['checkpoint'] is None
        assert q.finish('a', t['token'], True, {'control': True})

    for value in (float('nan'), float('inf'), -float('inf'), 0, True, 1e100):
        check(f'claim lease {value!r}', lambda q, r, v=value: lease_case(q, r, v))
        check(f'heartbeat lease {value!r}', lambda q, r, v=value: heartbeat_case(q, r, v))
    for value in (float('nan'), float('inf'), 1.5, 0, True, 5):
        check(f'capacity {value!r}', lambda q, r, v=value: capacity_case(q, r, v))

    def recovery(q, root):
        submit(q)
        t = q.claim(lease=.25)
        with q.tx() as c:
            c.execute("UPDATE tasks SET expiry=0 WHERE id='a'")
        assert q.claim() is None
        assert q.snapshot()['tasks'][0]['status'] == 'quarantined'
        must_reject(lambda: q.recover('a', confirmed_dead='false'))
        assert q.snapshot()['tasks'][0]['status'] == 'quarantined'
        q.recover('a', confirmed_dead=True)
        second = q.claim()
        assert second['token'] != t['token']
        assert not q.finish('a', t['token'], True, {})
        assert q.finish('a', second['token'], True, {})

    def workspace_failure(q, root):
        submit(q, 'a', '07', 'qa'); submit(q, 'b', '04', 'docs')
        workspace = root / 'work'; workspace.mkdir()
        (workspace / '07').write_text('simulated invalid workspace parent')
        module.run(q, workspace, workers=2, once=True)
        tasks = {x['id']: x for x in q.snapshot()['tasks']}
        assert tasks['a']['status'] == 'queued', tasks['a']
        assert tasks['b']['status'] == 'done', tasks['b']
        assert 'error_type' in tasks['a']['result']

    def valid_controls(q, root):
        submit(q)
        t = q.claim(lease=.5, max_workers=1)
        assert math.isfinite(t['expiry'])
        assert q.heartbeat('a', t['token'], 'ok', lease=1)
        assert q.finish('a', t['token'], True, {'test': 'valid'})
        assert q.snapshot()['tasks'][0]['status'] == 'done'

    check('explicit recovery confirmation', recovery)
    check('workspace failure isolation', workspace_failure)
    check('valid finite lease and completion', valid_controls)
    for name, passed, detail in results:
        print(('PASS' if passed else 'FAIL') + ' ' + name + (': ' + detail if detail else ''))
    count = sum(x[1] for x in results)
    print(f'{count}/{len(results)} independent contract checks passed')
    return int(count != len(results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    payload = args.source.read_bytes()
    print('source Git blob:', hashlib.sha1(f'blob {len(payload)}\0'.encode() + payload).hexdigest())
    spec = importlib.util.spec_from_file_location('candidate_runtime', args.source)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return verify(module)


if __name__ == '__main__':
    raise SystemExit(main())
