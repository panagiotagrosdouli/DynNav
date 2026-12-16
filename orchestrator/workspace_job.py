"""Run a trusted, read-only work package in a pinned local Git checkout."""
import argparse
import os
import re
import subprocess
from pathlib import Path


def run(mirror, commit, command):
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('full Git commit required')
    mirror = Path(mirror).resolve(strict=True)
    checkout = Path.cwd() / 'checkout'
    subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', 'clone', '--no-hardlinks', '--no-checkout', '--', str(mirror), str(checkout)], check=True)
    subprocess.run(['git', '-C', str(checkout), '-c', 'core.hooksPath=/dev/null', 'checkout', '--detach', commit], check=True)
    actual = subprocess.check_output(['git', '-C', str(checkout), 'rev-parse', 'HEAD'], text=True).strip()
    if actual != commit:
        raise RuntimeError('checkout mismatch')
    print('source_commit=' + actual, flush=True)
    subprocess.run(command, cwd=checkout, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, check=True)
    if subprocess.check_output(['git', '-C', str(checkout), 'status', '--porcelain'], text=True).strip():
        raise RuntimeError('read-only work package modified checkout')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mirror', required=True)
    p.add_argument('--commit', required=True)
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    cmd = a.command[1:] if a.command[:1] == ['--'] else a.command
    if not cmd:
        p.error('trusted command required')
    run(a.mirror, a.commit, cmd)


if __name__ == '__main__':
    main()
