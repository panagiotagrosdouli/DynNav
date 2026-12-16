"""Bounded Linux subprocess workers; no GitHub credentials in child environment."""
import argparse
import concurrent.futures
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time

from .store import Store, overlap, safe_path

ROOT = Path(__file__).resolve().parent
REPO = 'panagiotagrosdouli/DynNav'
TEST_CODE = '''import sys,unittest
suite=unittest.defaultTestLoader.discover(sys.argv[1],pattern=sys.argv[2])
r=unittest.TextTestRunner(verbosity=2).run(suite)
print("executed_tests=",r.testsRun,"skipped=",len(r.skipped))
sys.exit(0 if r.testsRun>len(r.skipped) and r.wasSuccessful() else 1)
'''


def load_config(path):
    cfg=json.loads(Path(path).read_text())
    if set(cfg['agents'])!={f'{i:02}' for i in range(1,13)} or cfg['repository']!=REPO:
        raise ValueError('only the twelve DynNav roles are permitted')
    for key,lo,hi in [('max_workers',1,12),('lease_seconds',10,600),('poll_seconds',1,60),('max_log_bytes',65536,20000000),('max_file_mb',16,4096),('memory_mb',256,65536)]:
        if type(cfg[key]) is not int or not lo<=cfg[key]<=hi: raise ValueError('invalid '+key)
    if cfg['poll_seconds']*3>=cfg['lease_seconds'] or cfg['daily_api_cents']!=0 or cfg['monthly_api_cents']!=0:
        raise ValueError('invalid lease cadence or nonzero paid API budget')
    if type(cfg['allow_local_codex']) is not bool: raise ValueError('invalid backend flag')
    for a in cfg['agents'].values():
        if (not a['paths'] or not all(safe_path(p) for p in a['paths']) or not a['prompt']
                or not all(type(a[k]) is int and a[k]>0 for k in ('max_seconds','daily_seconds','monthly_seconds'))
                or a['max_seconds']>a['daily_seconds'] or a['daily_seconds']>a['monthly_seconds']):
            raise ValueError('invalid role policy')
    return cfg


class Worker:
    def __init__(self,store,source,root,stop):
        self.store,self.source,self.root,self.stop=store,Path(source).resolve(),Path(root).resolve(),stop

    def execute(self,claim):
        s,token,attempt=claim; cfg=self.store.config
        folder=self.root/s['agent']/s['id']/token
        repo=folder/'checkout'; home=folder/'home'; log=folder/'execution.log'
        branch=f"ultimate/runtime/agent-{s['agent']}/{s['id']}-{token[:12]}"
        start=time.monotonic(); deadline=start+s['timeout']; steps=[]; proc=None
        report={'branch':branch,'source_sha':s['sha'],'commit':None,'log':str(log),'steps':steps,'attempt':attempt}
        env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(home),'LANG':'C.UTF-8',
             'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0',
             'PYTHONNOUSERSITE':'1','CODEX_HOME':str(home/'.codex')}

        def pulse(stage):
            if self.stop.is_set() or not self.store.heartbeat(s['id'],token,{'stage':stage,'workspace':str(repo),'branch':branch}):
                raise RuntimeError('stop requested or lease lost')
            if time.monotonic()>=deadline: raise TimeoutError('task wall-time limit')

        def kill_group(p):
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait()

        def run(argv,cwd,stage,capture=False):
            nonlocal proc
            pulse(stage)
            out=folder/'capture.txt' if capture else log
            with out.open('wb' if capture else 'ab') as stream:
                proc=subprocess.Popen(['prlimit',f"--as={cfg['memory_mb']*1048576}",f"--fsize={cfg['max_file_mb']*1048576}",
                    f"--cpu={s['timeout']}",'--',*argv],cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
                try:
                    while proc.poll() is None:
                        pulse(stage)
                        if out.stat().st_size>cfg['max_log_bytes']: raise RuntimeError('log size limit')
                        time.sleep(min(.25,cfg['poll_seconds']))
                    code=proc.returncode
                finally:
                    # Even a successful parent can leave descendants in its process group.
                    kill_group(proc)
                    proc=None
            pulse(stage)
            if out.stat().st_size>cfg['max_log_bytes']: raise RuntimeError('log size limit')
            steps.append({'stage':stage,'exit_code':code})
            if code!=0: raise RuntimeError(stage+' exited '+str(code))
            return out.read_text(errors='strict').rstrip('\n') if capture else None

        def git(args,stage,capture=False):
            return run(['git','-c','core.hooksPath=/dev/null',*args],repo,stage,capture)

        ok=False
        try:
            repo.mkdir(parents=True,exist_ok=False); home.mkdir()
            git(['init','-q'],'init')
            git(['fetch','--no-tags','--depth=1',str(self.source),s['sha']],'fetch-pinned')
            git(['checkout','-q','-b',branch,s['sha']],'checkout')
            if git(['rev-parse','HEAD'],'pin',True)!=s['sha']: raise RuntimeError('checkout mismatch')
            report['commit']=s['sha']
            test_dir=repo/s['test_dir']
            if not test_dir.resolve().is_relative_to(repo) or not test_dir.is_dir(): raise ValueError('invalid test directory')
            if s['kind']=='codex-local':
                if not cfg['allow_local_codex'] or not shutil.which('codex'): raise RuntimeError('local Codex backend unavailable')
                role=cfg['agents'][s['agent']]
                prompt=role['prompt']+'\nTask: '+s['prompt']+'\nOnly edit these paths: '+json.dumps(s['paths'])+'. Do not commit, push, access credentials, actuate hardware, deploy or alter acceptance gates. Report failures.'
                run(['codex','--oss','--local-provider','ollama','-a','never','exec','--sandbox','workspace-write','--json',prompt],repo,'codex-local')
                if git(['rev-parse','HEAD'],'verify-uncommitted',True)!=s['sha']: raise RuntimeError('agent changed HEAD')
                changed=git(['status','--porcelain=v1','-z','--untracked-files=all'],'scope',True).split('\0')
                paths=[]
                for item in filter(None,changed):
                    if len(item)<4 or item[0] in 'RC' or item[1] in 'RC': raise RuntimeError('rename or invalid status requires review')
                    p=item[3:]
                    if not safe_path(p) or not any(p==r or p.startswith(r+'/') for r in s['paths']): raise RuntimeError('out-of-scope change')
                    paths.append(p)
                if not paths: raise RuntimeError('no changes; report retained, no candidate')
                git(['add','--',*paths],'stage')
                git(['-c','user.name=DynNav Runtime','-c','user.email=dynnav-runtime@invalid','commit','-m','Candidate '+s['id']],'commit')
                report['commit']=git(['rev-parse','HEAD'],'candidate-sha',True)
            run([sys.executable,'-c',TEST_CODE,s['test_dir'],s['pattern']],repo,'tests')
            if git(['rev-parse','HEAD'],'post-test-pin',True)!=report['commit']: raise RuntimeError('test changed HEAD')
            if git(['status','--porcelain','--untracked-files=no'],'post-test-clean',True): raise RuntimeError('tracked changes after tests')
            ok=True
        except Exception as exc:
            report['error']=type(exc).__name__+': '+str(exc)[:500]
        finally:
            if proc is not None: kill_group(proc)
            report.update(elapsed_seconds=round(time.monotonic()-start,3),tests_passed=ok,api_cost_cents=0,
                          scope='local execution; no physical/simulation/remote CI claim')
            self.store.finish(s['id'],token,ok,report)
        return report


def scheduler(store,source,root,once=False):
    stop=threading.Event(); root=Path(root).resolve(); root.mkdir(parents=True,exist_ok=True)
    # One scheduler per database on this host. SQLite also fences individual claims.
    lock=Path(store.path+'.scheduler.lock')
    with lock.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        old={sig:signal.signal(sig,lambda *_:stop.set()) for sig in (signal.SIGTERM,signal.SIGINT)}
        try:
            worker=Worker(store,source,root,stop); active=set()
            with concurrent.futures.ThreadPoolExecutor(max_workers=store.config['max_workers']) as pool:
                try:
                    while not stop.is_set():
                        done={f for f in active if f.done()}
                        for future in done: future.result()
                        active-=done
                        while len(active)<store.config['max_workers'] and not stop.is_set():
                            claim=store.claim()
                            if claim is None: break
                            active.add(pool.submit(worker.execute,claim))
                        if once and not active: break
                        stop.wait(store.config['poll_seconds'])
                finally:
                    stop.set()
        finally:
            stop.set()
            for sig,handler in old.items(): signal.signal(sig,handler)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default=str(ROOT/'config.json')); p.add_argument('--db',required=True)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('status'); q=sub.add_parser('enqueue'); q.add_argument('manifest')
    r=sub.add_parser('run'); r.add_argument('--source',required=True); r.add_argument('--workspaces',required=True); r.add_argument('--once',action='store_true')
    d=sub.add_parser('dashboard'); d.add_argument('--port',type=int,default=8765)
    c=sub.add_parser('control'); c.add_argument('action'); c.add_argument('--target'); c.add_argument('--value')
    a=p.parse_args(); db=Path(a.db).resolve(); db.parent.mkdir(parents=True,exist_ok=True)
    os.umask(0o077); store=Store(db,load_config(a.config))
    if a.command=='status': print(json.dumps(store.status(),indent=2))
    elif a.command=='enqueue': print(store.enqueue(json.loads(Path(a.manifest).read_text())))
    elif a.command=='run': scheduler(store,a.source,a.workspaces,a.once)
    elif a.command=='control': store.control(a.action,a.target,int(a.value) if a.action=='priority' else a.value)
    else:
        from .dashboard import serve
        serve(store,a.port)


if __name__=='__main__': main()
