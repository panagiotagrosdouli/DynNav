"""Bounded local worker, with isolated checkout and retained attempt logs.

Trusted task commands are not a security sandbox. Run under a dedicated OS user
with no credentials, or an externally isolated container. No push or AI API.
"""
import hashlib
import os
import re
import signal
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class Runner:
    def __init__(self, store, root, stop):
        self.store, self.root, self.stop = store, Path(root).resolve(), stop
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)

    def run(self, spec, token):
        start = time.monotonic()
        base = self.root / f"agent-{spec['agent']:02d}" / f"{spec['id']}-{token}"
        base.mkdir(mode=0o700, parents=True, exist_ok=False)
        work, log = base / 'checkout', base / 'execution.log'
        home = base / 'home'
        home.mkdir(mode=0o700)
        branch = f"ultimate/runtime/agent-{spec['agent']:02d}/{spec['id']}-{token[:12]}"
        # No inherited API/GitHub credentials, user Git config, or interactive prompts.
        env = {'PATH':os.environ.get('PATH','/usr/bin:/bin'), 'HOME':str(home),
               'LANG':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1','GIT_TERMINAL_PROMPT':'0',
               'GIT_CONFIG_GLOBAL':'/dev/null','PYTHONDONTWRITEBYTECODE':'1',
               'GIT_ALLOW_PROTOCOL':'file'}
        result = {'branch':branch,'source_sha':spec['sha'],'exit_code':None,'reason':'setup_failed'}
        proc = None
        deadline = start + spec['timeout']
        try:
            with log.open('wb') as out:
                def command(argv, cwd):
                    nonlocal proc
                    if self.stop.is_set() or time.monotonic() >= deadline:
                        raise TimeoutError('stopped_or_timeout')
                    if not self.store.heartbeat(spec['id'],token):
                        raise TimeoutError('lease_lost_or_stopped')
                    proc = subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                                            stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
                    try:
                        next_heartbeat = 0
                        while proc.poll() is None:
                            now = time.monotonic()
                            if log.stat().st_size > 8*1024*1024:
                                raise TimeoutError('log_limit')
                            if self.stop.is_set() or now >= deadline:
                                raise TimeoutError('stopped' if self.stop.is_set() else 'timeout')
                            if now >= next_heartbeat:
                                if not self.store.heartbeat(spec['id'],token):
                                    raise TimeoutError('lease_lost_or_stopped')
                                next_heartbeat = now + 2
                            time.sleep(.05)
                        return proc.returncode
                    finally:
                        # Kill remaining group members before releasing any lease.
                        try:
                            os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        proc.wait()
                        proc = None
                git = ['git','-c','core.hooksPath=/dev/null']
                setup = [(git+['clone','--no-local','--no-checkout','--',spec['source'],str(work)],base),
                         (git+['checkout','--detach',spec['sha']],work),
                         (git+['switch','-c',branch],work),
                         (git+['remote','remove','origin'],work)]
                for argv,cwd in setup:
                    if command(argv,cwd):
                        raise RuntimeError('git setup failed')
                if not self.store.heartbeat(spec['id'],token):
                    raise TimeoutError('lease_lost_or_stopped')
                result['exit_code'] = command(spec['argv'],work)
                result['reason'] = 'command_passed' if result['exit_code']==0 else 'command_failed'
                ref=work/'.git'/'refs'/'heads'/branch
                if ref.is_file():
                    head=ref.read_text().strip()
                    if re.fullmatch(r'[0-9a-f]{40}',head): result['latest_commit']=head
        except (OSError, RuntimeError, TimeoutError) as exc:
            result['reason'] = str(exc) if isinstance(exc, TimeoutError) else type(exc).__name__
        finally:
            result['elapsed_seconds'] = round(time.monotonic()-start,6)
            if log.exists():
                digest = hashlib.sha256()
                with log.open('rb') as f:
                    for block in iter(lambda:f.read(1024*1024),b''):
                        digest.update(block)
                result['log_sha256'] = digest.hexdigest()
            result['attempt'] = token
            self.store.finish(spec['id'],token,result['reason']=='command_passed',result)
        return result


def supervise(store, root, stop, *, once=False):
    """Poll durable queue, run up to configured concurrent worker slots."""
    runner = Runner(store,root,stop)
    active = set()
    with ThreadPoolExecutor(max_workers=store.workers) as pool:
        while not stop.is_set():
            for f in list(active):
                if f.done():
                    f.result()  # unexpected errors leave lease for quarantine, not success
                    active.remove(f)
            if store.snapshot()['stopped']:
                stop.set()
                break
            claimed = None
            if len(active)<store.workers:
                claimed = store.claim()
                if claimed:
                    active.add(pool.submit(runner.run,*claimed))
            if once and not active and not claimed:
                break
            if not claimed:
                stop.wait(.1 if once else 1)
