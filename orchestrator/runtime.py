"""Single-host DynNav scheduler. Trusted local operator inputs only."""
import argparse
import calendar
import concurrent.futures
import contextlib
import fcntl
import json
import math
import os
import re
import signal
import sqlite3
import sys
import subprocess
import time
import threading
import uuid
from pathlib import Path

AGENTS = json.loads(Path(__file__).with_name('agents.json').read_text())
if [a['id'] for a in AGENTS]!=list(range(1,13)): raise ValueError('expected twelve agent configurations')
ROLES = [a['role'] for a in AGENTS]
SHA = re.compile(r"[0-9a-f]{40}")
ID = re.compile(r"[A-Za-z0-9_-]{1,80}")

def validate_lease(value):
    if type(value) not in (int, float) or not 0 < value <= 3600 or not math.isfinite(value):
        raise ValueError('lease must be finite and in (0, 3600] seconds')


def validate_workers(value):
    if type(value) is not int or not 1 <= value <= 12:
        raise ValueError('workers must be an integer in [1, 12]')


class Queue:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(mode=0o700,parents=True, exist_ok=True)
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS agents(id INTEGER PRIMARY KEY, role TEXT, paused INTEGER DEFAULT 0)")
            c.execute("CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, agent INTEGER, priority INTEGER, spec TEXT, status TEXT, attempts INTEGER DEFAULT 0, token TEXT, heartbeat REAL, lease REAL, result TEXT, not_before REAL DEFAULT 0, FOREIGN KEY(agent) REFERENCES agents(id))")
            c.execute("CREATE TABLE IF NOT EXISTS usage(token TEXT PRIMARY KEY, task TEXT, started REAL, seconds INTEGER, actual REAL)")
            c.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, at REAL, task TEXT, event TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS publications(task TEXT PRIMARY KEY, status TEXT, detail TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY, stopped INTEGER)")
            c.execute("INSERT OR IGNORE INTO control VALUES(1,0)")
            c.executemany("INSERT OR IGNORE INTO agents(id,role) VALUES(?,?)", enumerate(ROLES,1))
        self.path.chmod(0o600)

    @contextlib.contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    @staticmethod
    def event(c, task, event):
        c.execute("INSERT INTO events(at,task,event) VALUES(?,?,?)", (time.time(),task,event))

    def add(self, s):
        if not ID.fullmatch(s['id']) or type(s['agent']) is not int or not 1<=s['agent']<=12 or not SHA.fullmatch(s['sha']):
            raise ValueError('invalid task identity')
        if s['kind'] not in ('audit','test','codex') or type(s['seconds']) is not int or not 1<=s['seconds']<=AGENTS[s['agent']-1]['daily_worker_seconds']:
            raise ValueError('invalid task type or time limit')
        if type(s['priority']) is not int or not 0<=s['priority']<=4:
            raise ValueError('invalid priority')
        if s['kind'] in ('test','codex'):
            if not isinstance(s.get('commands'),list) or not s['commands'] or any(not isinstance(a,list) or not a or any(not isinstance(x,str) or not x for x in a) for a in s['commands']):
                raise ValueError('trusted test command vectors required')
        if s['kind']=='codex':
            if not all(isinstance(s.get(k),str) and s[k].strip() for k in ('objective','acceptance')) or not isinstance(s.get('paths'),list) or not s['paths']:
                raise ValueError('Codex objective, acceptance and paths required')
            for path in s['paths']:
                if not isinstance(path,str) or not path or Path(path).is_absolute() or any(x in ('.','..','.git') for x in path.split('/')):
                    raise ValueError('invalid allowed path')
        deps=s.get('deps',[])
        if not isinstance(deps,list) or s['id'] in deps or len(set(deps))!=len(deps):
            raise ValueError('invalid dependencies')
        with self.tx() as c:
            if any(not c.execute('SELECT 1 FROM tasks WHERE id=?',(d,)).fetchone() for d in deps):
                raise ValueError('dependencies must already exist')
            c.execute("INSERT INTO tasks(id,agent,priority,spec,status) VALUES(?,?,?,?,'queued')",(s['id'],s['agent'],s['priority'],json.dumps(s,sort_keys=True)))
            self.event(c,s['id'],'queued')

    def claim(self, daily=3600, monthly=36000, lease_seconds=30, codex=False, workers=2):
        validate_lease(lease_seconds)
        validate_workers(workers)
        if any(type(n) is not int or n < 0 for n in (daily, monthly)) or type(codex) is not bool:
            raise ValueError('invalid budget or Codex enable flag')
        now=time.time(); day=int(now//86400)*86400; month=calendar.timegm((*time.gmtime(now)[:2],1,0,0,0))
        with self.tx() as c:
            if c.execute('SELECT stopped FROM control').fetchone()[0]: return None
            # Quarantine expired work: never assume an orphan process or external side effect died.
            for row in c.execute("SELECT id FROM tasks WHERE status='running' AND lease<=?",(now,)).fetchall():
                c.execute("UPDATE tasks SET status='recovery' WHERE id=?",(row['id'],)); self.event(c,row['id'],'lease expired; reconcile before retry')
            used=lambda start:c.execute('SELECT COALESCE(SUM(seconds),0) FROM usage WHERE started>=?',(start,)).fetchone()[0]
            d,m=used(day),used(month)
            active=c.execute("SELECT agent,spec FROM tasks WHERE status IN ('running','recovery')").fetchall()
            if len(active) >= workers: return None
            for row in c.execute("SELECT t.* FROM tasks t JOIN agents a ON a.id=t.agent WHERE t.status='queued' AND a.paused=0 AND t.not_before<=? ORDER BY priority,id",(now,)).fetchall():
                s=json.loads(row['spec']); n=s['seconds']
                if s['kind']=='codex' and not codex: continue
                if any(a['agent']==row['agent'] for a in active): continue
                # Conservative global write lock for Codex tasks; read-only audits use isolated clones.
                if s['kind']=='codex' and any(json.loads(a['spec'])['kind']=='codex' for a in active): continue
                if any(c.execute('SELECT status FROM tasks WHERE id=?',(x,)).fetchone()[0]!='done' for x in s.get('deps',[])): continue
                if d+n>daily or m+n>monthly: continue
                agent_used=lambda since:c.execute('SELECT COALESCE(SUM(u.seconds),0) FROM usage u JOIN tasks t ON t.id=u.task WHERE t.agent=? AND u.started>=?',(row['agent'],since)).fetchone()[0]
                config=AGENTS[row['agent']-1]
                if agent_used(day)+n>config['daily_worker_seconds'] or agent_used(month)+n>config['monthly_worker_seconds']: continue
                token=uuid.uuid4().hex
                c.execute("UPDATE tasks SET status='running',attempts=attempts+1,token=?,heartbeat=?,lease=? WHERE id=?",(token,now,now+lease_seconds,row['id']))
                c.execute('INSERT INTO usage VALUES(?,?,?,?,NULL)',(token,row['id'],now,n))
                self.event(c,row['id'],'claimed'); return dict(s,token=token)
            return None

    def pulse(self, task, lease_seconds=30):
        validate_lease(lease_seconds)
        now=time.time()
        with self.tx() as c:
            if c.execute('SELECT stopped FROM control').fetchone()[0]: return False
            return c.execute("UPDATE tasks SET heartbeat=?,lease=? WHERE id=? AND token=? AND status='running' AND lease>?",(now,now+lease_seconds,task['id'],task['token'],now)).rowcount==1

    def finish(self, task, ok, result, elapsed):
        with self.tx() as c:
            r=c.execute("UPDATE tasks SET status=?,result=?,lease=NULL WHERE id=? AND token=? AND status='running' AND lease>?",('done' if ok else 'failed',json.dumps(result),task['id'],task['token'],time.time()))
            if r.rowcount!=1: raise RuntimeError('lost lease; preserve workspace for reconciliation')
            c.execute('UPDATE usage SET actual=? WHERE token=?',(elapsed,task['token'])); self.event(c,task['id'],'done' if ok else 'failed')
            if not ok and task['kind']=='audit' and not c.execute('SELECT stopped FROM control').fetchone()[0]:
                c.execute("UPDATE tasks SET status='queued',token=NULL,not_before=? WHERE id=? AND attempts<3",(time.time()+30,task['id']))

    def control(self, action, value=None, priority=None):
        with self.tx() as c:
            if action in ('stop','resume-all'):
                c.execute('UPDATE control SET stopped=?',(int(action=='stop'),))
                if action == 'stop':
                    # Fence every in-flight attempt in the same transaction. Resume
                    # must not revive its lease; an operator verifies orphan death.
                    for row in c.execute("SELECT id FROM tasks WHERE status='running'").fetchall():
                        c.execute("UPDATE tasks SET status='recovery' WHERE id=?", (row['id'],))
                        self.event(c,row['id'],'emergency stop; reconcile before retry')
            elif action in ('pause','resume'):
                if type(value) is not int or not 1<=value<=12: raise ValueError('agent id')
                c.execute('UPDATE agents SET paused=? WHERE id=?',(int(action=='pause'),value))
            elif action=='priority':
                if type(priority) is not int or not 0<=priority<=4: raise ValueError('priority')
                if c.execute("UPDATE tasks SET priority=? WHERE id=? AND status='queued'",(priority,value)).rowcount!=1: raise ValueError('not queued')
            elif action=='retry':
                if c.execute("UPDATE tasks SET status='queued',token=NULL WHERE id=? AND status='failed' AND attempts<3",(value,)).rowcount!=1: raise ValueError('not retryable; recovery requires operator reconciliation')
            elif action=='reconcile':
                # Local operator must first establish that no child or side effect remains.
                if c.execute("UPDATE tasks SET status='failed',token=NULL WHERE id=? AND status='recovery'",(value,)).rowcount!=1: raise ValueError('not in recovery')
            else: raise ValueError('unknown action')
            self.event(c,str(value),action)

    def begin_publication(self, task_id):
        with self.tx() as c:
            if c.execute('SELECT stopped FROM control').fetchone()[0]: raise RuntimeError('emergency stop')
            row=c.execute("SELECT spec,result FROM tasks WHERE id=? AND status='done'",(task_id,)).fetchone()
            if row is None: raise ValueError('completed checkpoint required')
            spec,result=json.loads(row['spec']),json.loads(row['result'])
            if spec['kind']!='codex' or not result.get('commit') or result['commit']==spec['sha'] or result.get('exit')!=0: raise ValueError('tested Codex commit required')
            c.execute("INSERT INTO publications VALUES(?,'publishing',NULL)",(task_id,)); self.event(c,task_id,'publication started')
            return spec,result

    def end_publication(self, task_id, status, detail):
        with self.tx() as c:
            if c.execute("UPDATE publications SET status=?,detail=? WHERE task=? AND status='publishing'",(status,json.dumps(detail),task_id)).rowcount!=1: raise RuntimeError('publication reconciliation required')
            self.event(c,task_id,status)

    def snapshot(self):
        with self.tx() as c:
            return {k:[dict(x) for x in c.execute(sql)] for k,sql in {'agents':'SELECT * FROM agents ORDER BY id','tasks':"SELECT id,agent,priority,status,attempts,heartbeat,lease,result,json_extract(spec,'$.sha') AS source_sha,json_extract(spec,'$.kind') AS kind FROM tasks ORDER BY priority,id",'usage':'SELECT task,started,seconds,actual FROM usage','events':'SELECT * FROM events ORDER BY seq DESC LIMIT 100','control':'SELECT * FROM control','publications':'SELECT * FROM publications'}.items()}


def execute(q, task, repo, root, codex=False):
    start=time.monotonic(); workspace=root/task['token']; workspace.mkdir(mode=0o700,parents=True); log=workspace/'run.log'; clone=workspace/'repo'
    # No inherited GitHub or API credentials. Use only a dedicated CODEX_HOME if enabled.
    env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL') if k in os.environ}
    env.update(HOME=str(workspace),GIT_CONFIG_NOSYSTEM='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_GLOBAL='/dev/null',PYTHONNOUSERSITE='1',GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='safe.directory',GIT_CONFIG_VALUE_0=str(repo.resolve()))
    result={'workspace':str(clone),'sha':task['sha'],'branch':f"runtime/agent-{task['agent']:02d}/{task['id']}-{task['token'][:8]}",'exit':None,'paid_api_cost':None}
    def run(argv,cwd):
        with log.open('ab') as out:
            if time.monotonic()-start>=task['seconds'] or not q.pulse(task): raise TimeoutError('time limit or stop/lost lease')
            # Set resource limits in a fresh process, not preexec_fn in a threaded parent.
            launcher='import os,resource,sys; resource.setrlimit(resource.RLIMIT_FSIZE,(2147483648,2147483648)); resource.setrlimit(resource.RLIMIT_CPU,(int(sys.argv[1]),int(sys.argv[1])+1)); os.execvpe(sys.argv[2],sys.argv[2:],os.environ)'
            p=subprocess.Popen([sys.executable,'-c',launcher,str(task['seconds']),*argv],cwd=cwd,env=env,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,stdin=subprocess.DEVNULL)
            try:
                last=0.0
                while p.poll() is None:
                    now=time.monotonic()
                    if now-start>=task['seconds'] or log.stat().st_size>10_000_000 or (now-last>=1 and not q.pulse(task)):
                        raise TimeoutError('time/log limit or stop/lost lease')
                    if now-last>=1: last=now
                    time.sleep(.15)
                if p.returncode: raise RuntimeError(f'command exit {p.returncode}')
            finally:
                # Kill remaining process-group children as well as a running leader.
                with contextlib.suppress(ProcessLookupError): os.killpg(p.pid,signal.SIGKILL)
                p.wait()
    try:
        run(['git','init','-q',str(clone)],workspace)
        run(['git','-c','core.hooksPath=/dev/null','fetch','--depth=1','--no-tags',str(repo),task['sha']],clone)
        run(['git','-c','core.hooksPath=/dev/null','checkout','-b',result['branch'],task['sha']],clone)
        if task['kind']=='audit':
            run(['git','log','-1','--format=%H %s'],clone); run(['git','ls-tree','-r','--name-only','HEAD'],clone)
        elif task['kind']=='test':
            # Commands are trusted local operator config, NEVER imported from GitHub text.
            for argv in task['commands']: run(argv,clone)
        elif codex:
            # Local model only; remote/paid providers deliberately unsupported in v1.
            prompt=AGENTS[task['agent']-1]['system_prompt']+'\nRole: '+ROLES[task['agent']-1]+'\nTask: '+task['objective']+'\nPaths: '+json.dumps(task['paths'])+'\nAcceptance: '+task['acceptance']
            run(['codex','--ask-for-approval','never','exec','--oss','--local-provider','ollama','--sandbox','workspace-write','--json',prompt],clone)
            for argv in task['commands']: run(argv,clone)
            changed=subprocess.check_output(['git','status','--porcelain','-z','--untracked-files=all'],cwd=clone,env=env,timeout=10).decode().split('\0')
            allowed=task['paths']
            if any(x and (x[:2].strip() not in ('M','??','A','D') or not any(x[3:]==a or x[3:].startswith(a.rstrip('/')+'/') for a in allowed)) for x in changed): raise RuntimeError('changes outside assigned paths or unsupported rename')
            if not q.pulse(task): raise RuntimeError('lost lease before checkpoint')
            current=subprocess.check_output(['git','rev-parse','HEAD'],cwd=clone,env=env,timeout=10).decode().strip()
            branch=subprocess.check_output(['git','branch','--show-current'],cwd=clone,env=env,timeout=10).decode().strip()
            if current!=task['sha'] or branch!=result['branch']: raise RuntimeError('unexpected commit or branch')
            if any(changed):
                run(['git','-c','core.hooksPath=/dev/null','add','--all'],clone)
                run(['git','-c','core.hooksPath=/dev/null','-c','user.name=DynNav Runtime','-c','user.email=runtime@dynnav.invalid','commit','-m','Agent checkpoint '+task['id']],clone)
            usage=[]
            for line in log.read_text(errors='replace').splitlines():
                try: event=json.loads(line)
                except ValueError: continue
                if isinstance(event,dict) and event.get('type')=='turn.completed' and isinstance(event.get('usage'),dict):
                    usage.append({k:v for k,v in event['usage'].items() if type(v) is int and v>=0})
            result['model_usage']=usage or None
            result['commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=clone,env=env,timeout=10).decode().strip()
        else: raise RuntimeError('Codex disabled')
        result.update(exit=0,paid_api_cost=0 if task['kind']=='audit' else None)
        q.finish(task,True,result,time.monotonic()-start)
    except Exception as e:
        result.update(error=type(e).__name__+': '+str(e),paid_api_cost=0 if task['kind']=='audit' else None)
        q.finish(task,False,result,time.monotonic()-start)


def supervise(q, repo, root, workers=2, daily=3600, monthly=36000, once=False, codex=False, stopping=None):
    validate_workers(workers)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    # Single scheduler process per database; locks are real OS locks, not JSON flags.
    with open(str(q.path)+'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            active=set()
            while True:
                if stopping is not None and stopping.is_set(): q.control('stop')
                for f in list(active):
                    if f.done():
                        active.remove(f)
                        try: f.result()
                        except Exception as e:
                            with q.tx() as c: q.event(c,'scheduler','worker exception: '+type(e).__name__)
                if q.snapshot()['control'][0]['stopped'] and not active: return
                while len(active)<workers:
                    t=q.claim(daily,monthly,codex=codex,workers=workers)
                    if t is None: break
                    active.add(pool.submit(execute,q,t,repo,root,codex))
                if once and not active: return
                time.sleep(.25 if active else 5)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',type=Path,required=True); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('add'); a.add_argument('file',type=Path)
    a=sub.add_parser('run'); a.add_argument('--repo',type=Path,required=True); a.add_argument('--workspaces',type=Path,required=True); a.add_argument('--workers',type=int,default=2); a.add_argument('--daily-seconds',type=int,default=3600); a.add_argument('--monthly-seconds',type=int,default=36000); a.add_argument('--once',action='store_true'); a.add_argument('--local-codex',action='store_true'); a.add_argument('--fixture',action='store_true')
    sub.add_parser('status'); a=sub.add_parser('control'); a.add_argument('action'); a.add_argument('value',nargs='?'); a.add_argument('--priority',type=int)
    args=p.parse_args(); q=Queue(args.db)
    if args.cmd=='add': q.add(json.loads(args.file.read_text()))
    elif args.cmd=='status': print(json.dumps(q.snapshot(),indent=2))
    elif args.cmd=='control': q.control(args.action,int(args.value) if args.action in ('pause','resume') else args.value,args.priority)
    else:
        if not args.fixture:
            remote=subprocess.check_output(['git','-c','safe.directory='+str(args.repo.resolve()),'-C',str(args.repo),'remote','get-url','origin'],text=True,timeout=10).strip()
            if remote not in ('https://github.com/panagiotagrosdouli/DynNav.git','https://github.com/panagiotagrosdouli/DynNav','git@github.com:panagiotagrosdouli/DynNav.git'):
                p.error('source must be DynNav checkout; --fixture only for isolated tests')
        if args.daily_seconds<0 or args.monthly_seconds<0: p.error('negative budget')
        if args.local_codex and os.environ.get('DYNNAV_ISOLATED_WORKER')!='1': p.error('local Codex requires isolated host attestation')
        stopping=threading.Event()
        def stop(*_): stopping.set()
        signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
        supervise(q,args.repo.resolve(),args.workspaces.resolve(),args.workers,args.daily_seconds,args.monthly_seconds,args.once,args.local_codex,stopping)

if __name__=='__main__': main()
