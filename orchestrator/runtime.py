"""Single-host durable DynNav queue. Only trusted operator catalog commands run."""
import argparse
import contextlib
import datetime as dt
import fcntl
import json
import os
import re
import signal
import sqlite3
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class Queue:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.tx() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY, paused INTEGER DEFAULT 1);
            CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, agent TEXT REFERENCES agents(id),
              job TEXT NOT NULL, priority INTEGER NOT NULL, scope TEXT NOT NULL, deps TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'queued', attempts INTEGER DEFAULT 0,
              max_attempts INTEGER NOT NULL, available REAL DEFAULT 0, token TEXT, expires REAL,
              heartbeat REAL, checkpoint TEXT, result TEXT, reserve INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, time REAL, task TEXT, event TEXT, detail TEXT);
            CREATE TABLE IF NOT EXISTS charges(token TEXT PRIMARY KEY, day TEXT, month TEXT, amount INTEGER);
            CREATE TABLE IF NOT EXISTS controls(key TEXT PRIMARY KEY, value INTEGER);
            INSERT OR IGNORE INTO controls VALUES('stopped',1);
            ''')
            for i in range(1, 13):
                c.execute('INSERT OR IGNORE INTO agents(id) VALUES(?)', (f'{i:02}',))

    @contextlib.contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, isolation_level=None, timeout=15)
        c.row_factory = sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON')
            c.execute('PRAGMA busy_timeout=15000')
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    @staticmethod
    def event(c, task, event, detail=''):
        c.execute('INSERT INTO events(time,task,event,detail) VALUES(?,?,?,?)',
                  (time.time(), task, event, str(detail)[:2000]))

    def add(self, ident, agent, job, scope, priority=50, deps=(), attempts=2, reserve=0):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', ident) or not scope or type(attempts) is not int or attempts < 1 or type(reserve) is not int or reserve < 0:
            raise ValueError('invalid task')
        with self.tx() as c:
            for dep in deps:
                if dep == ident or not c.execute('SELECT 1 FROM tasks WHERE id=?', (dep,)).fetchone():
                    raise ValueError('dependencies must already exist')
            # Immutable dependency edges to pre-existing tasks imply a DAG.
            c.execute('INSERT INTO tasks(id,agent,job,priority,scope,deps,max_attempts,reserve) VALUES(?,?,?,?,?,?,?,?)',
                      (ident, agent, job, priority, scope, json.dumps(list(deps)), attempts, reserve))
            self.event(c, ident, 'queued')

    def control(self, action, target='', priority=None):
        with self.tx() as c:
            if action in ('stop', 'start'):
                c.execute("UPDATE controls SET value=? WHERE key='stopped'", (int(action == 'stop'),))
            elif action in ('pause', 'resume'):
                if not c.execute('UPDATE agents SET paused=? WHERE id=?', (int(action == 'pause'), target)).rowcount:
                    raise ValueError('unknown agent')
            elif action == 'priority':
                if not c.execute("UPDATE tasks SET priority=? WHERE id=? AND status='queued'", (int(priority), target)).rowcount:
                    raise ValueError('task not queued')
            elif action == 'reconcile-failed':
                # Local operator only: caller has confirmed all old processes/side effects are settled.
                if not c.execute("UPDATE tasks SET status='failed',token=NULL,expires=NULL WHERE id=? AND status='uncertain'", (target,)).rowcount:
                    raise ValueError('only quarantined tasks can be reconciled')
            elif action == 'retry':
                # Explicit reconciliation needed for uncertain external side effects.
                if not c.execute("UPDATE tasks SET status='queued',available=0,token=NULL,expires=NULL,attempts=0 WHERE id=? AND status='failed'", (target,)).rowcount:
                    raise ValueError('only known failed tasks can be retried')
            else:
                raise ValueError('unsupported control')
            self.event(c, target or None, action, priority if priority is not None else '')

    def claim(self, lease=60, workers=2, daily=0, monthly=0):
        if lease <= 0 or workers < 1 or min(daily, monthly) < 0:
            raise ValueError('invalid limits')
        with self.tx() as c:
            now = time.time()
            day = dt.datetime.fromtimestamp(now, dt.timezone.utc).date().isoformat()
            for row in c.execute("SELECT id FROM tasks WHERE status='running' AND expires<=?", (now,)).fetchall():
                c.execute("UPDATE tasks SET status='uncertain' WHERE id=?", (row['id'],))
                self.event(c, row['id'], 'quarantined', 'lease expired; reconcile before reuse')
            if c.execute("SELECT value FROM controls WHERE key='stopped'").fetchone()[0]:
                return None
            busy = c.execute("SELECT agent,scope FROM tasks WHERE status IN ('running','uncertain')").fetchall()
            if len(busy) >= workers:
                return None
            day_used = c.execute('SELECT COALESCE(SUM(amount),0) FROM charges WHERE day=?', (day,)).fetchone()[0]
            month_used = c.execute('SELECT COALESCE(SUM(amount),0) FROM charges WHERE month=?', (day[:7],)).fetchone()[0]
            rows = c.execute("SELECT t.* FROM tasks t JOIN agents a ON a.id=t.agent WHERE t.status='queued' AND a.paused=0 AND t.available<=? ORDER BY t.priority,t.id", (now,)).fetchall()
            for row in rows:
                if any(b['agent']==row['agent'] or b['scope']==row['scope'] for b in busy):
                    continue
                if any(c.execute('SELECT status FROM tasks WHERE id=?',(d,)).fetchone()[0]!='done' for d in json.loads(row['deps'])):
                    continue
                cost = row['reserve']
                if day_used+cost > daily or month_used+cost > monthly:
                    continue
                token = uuid.uuid4().hex
                c.execute("UPDATE tasks SET status='running',token=?,expires=?,heartbeat=?,attempts=attempts+1 WHERE id=?", (token,now+lease,now,row['id']))
                c.execute('INSERT INTO charges VALUES(?,?,?,?)',(token,day,day[:7],cost))
                self.event(c,row['id'],'claimed',token)
                return dict(c.execute('SELECT * FROM tasks WHERE id=?',(row['id'],)).fetchone())
        return None

    def heartbeat(self, task, lease=60, checkpoint=None):
        with self.tx() as c:
            now = time.time()
            if c.execute("SELECT value FROM controls WHERE key='stopped'").fetchone()[0]:
                return False
            return bool(c.execute("UPDATE tasks SET heartbeat=?,expires=?,checkpoint=COALESCE(?,checkpoint) WHERE id=? AND token=? AND status='running' AND expires>?",(now,now+lease,checkpoint,task['id'],task['token'],now)).rowcount)

    def finish(self, task, ok, result, uncertain=False):
        with self.tx() as c:
            now = time.time()
            row = c.execute("SELECT * FROM tasks WHERE id=? AND token=? AND status='running' AND expires>?",(task['id'],task['token'],now)).fetchone()
            if not row:
                return False  # fence expired or superseded worker
            status = 'uncertain' if uncertain else 'done' if ok else 'failed' if row['attempts']>=row['max_attempts'] else 'queued'
            c.execute('UPDATE tasks SET status=?,available=?,result=? WHERE id=?',(status,now+min(300,2**min(row['attempts'],8)),json.dumps(result),task['id']))
            self.event(c,task['id'],status)
            return True

    def snapshot(self):
        with self.tx() as c:
            return {k:[dict(r) for r in c.execute(query)] for k,query in {
                'agents':'SELECT * FROM agents ORDER BY id','tasks':'SELECT * FROM tasks ORDER BY id',
                'events':'SELECT * FROM events ORDER BY seq DESC LIMIT 100',
                'reserved_microdollars':'SELECT day, SUM(amount) amount FROM charges GROUP BY day',
                'controls':'SELECT * FROM controls'}.items()}


def run_task(q, task, catalog, root, lease=60):
    """Catalog is operator-owned; queue entries contain no executable strings."""
    job = catalog.get(task['job'])
    if (not job or job.get('agent') != task['agent'] or job.get('reserve',0) != task['reserve']
            or task['reserve'] != 0 or job.get('replay_safe') is not True):
        q.finish(task,False,{'error':'unapproved catalog entry'},uncertain=True)
        return
    workspace = root / task['agent'] / task['id'] / task['token']
    log = workspace / 'output.log'
    env = {k:os.environ[k] for k in ('PATH','LANG','LC_ALL') if k in os.environ}
    env.update(HOME=str(workspace),PYTHONUNBUFFERED='1',GIT_TERMINAL_PROMPT='0')
    argv = job.get('argv')
    # No shell and no injected credentials. Catalog commands must be trusted and replay-safe.
    start = time.monotonic()
    proc = None
    try:
        if not isinstance(argv,list) or not argv or not all(isinstance(a,str) for a in argv):
            raise ValueError('invalid command catalog')
        workspace.mkdir(parents=True,exist_ok=False)
        if not q.heartbeat(task,lease,str(log)):
            q.finish(task,False,{'error':'stopped before launch'},uncertain=True)
            return
        with log.open('wb') as out:
            wrapper = Path(__file__).with_name('exec_limit.py').resolve()
            argv = [sys.executable,str(wrapper),str(job.get('cpu_seconds',120)),
                    str(job.get('memory_bytes',1_073_741_824)),str(job.get('max_log_bytes',1_000_000)),*argv]
            proc = subprocess.Popen(argv,cwd=workspace,env=env,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
            reason = None
            while proc.poll() is None:
                if time.monotonic()-start > job.get('timeout',120):
                    reason = 'timeout'
                elif log.stat().st_size > job.get('max_log_bytes',1_000_000):
                    reason = 'log limit'
                elif not q.heartbeat(task,lease,str(log)):
                    reason = 'stop or lost lease'
                if reason:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(proc.pid,signal.SIGKILL)
                    proc.wait()
                    break
                time.sleep(min(.25,lease/4))
            # Remove descendants left in the original process group.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid,signal.SIGKILL)
            q.finish(task,proc.returncode==0 and not reason,{'exit':proc.returncode,'seconds':time.monotonic()-start,'log':str(log),'reason':reason},uncertain=bool(reason))
    except BaseException as exc:
        if proc and proc.poll() is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid,signal.SIGKILL)
            proc.wait()
        q.finish(task,False,{'error':type(exc).__name__},uncertain=True)
        if not isinstance(exc,Exception):
            raise


def supervise(q,catalog,root,workers=2,once=False,daily=0,monthly=0):
    # All supervisors sharing this SQLite file must be on the same host/filesystem.
    root = Path(root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    with open(str(q.path)+'.supervisor.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            active = set()
            try:
                while True:
                    for f in active.copy():
                        if f.done():
                            f.result()
                            active.remove(f)
                    while len(active)<workers:
                        task = q.claim(workers=workers,daily=daily,monthly=monthly)
                        if task is None:
                            break
                        active.add(pool.submit(run_task,q,task,catalog,root))
                    if once and not active:
                        return
                    time.sleep(.25 if active else 5)
            finally:
                q.control('stop')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--db',default='state/queue.sqlite3')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('status')
    for action in ('start','stop','pause','resume','retry','priority','reconcile-failed'):
        s=sub.add_parser(action)
        if action not in ('start','stop'):
            s.add_argument('target')
        if action=='priority':
            s.add_argument('priority',type=int)
    s=sub.add_parser('enqueue')
    for key in ('id','agent','job','scope'):
        s.add_argument(key)
    s.add_argument('--priority',type=int,default=50)
    s.add_argument('--depends',action='append',default=[])
    s.add_argument('--reserve',type=int,default=0)
    s=sub.add_parser('run')
    s.add_argument('--catalog',required=True)
    s.add_argument('--workspace',default='state/workspaces')
    s.add_argument('--workers',type=int,default=2)
    s.add_argument('--once',action='store_true')
    args=p.parse_args()
    q=Queue(args.db)
    if args.command=='status':
        print(json.dumps(q.snapshot(),indent=2))
    elif args.command=='enqueue':
        q.add(args.id,args.agent,args.job,args.scope,args.priority,args.depends,reserve=args.reserve)
    elif args.command=='run':
        if not 1<=args.workers<=12:
            p.error('workers must be between 1 and 12')
        signal.signal(signal.SIGTERM,lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
        try:
            supervise(q,json.loads(Path(args.catalog).read_text()),args.workspace,args.workers,args.once)
        except KeyboardInterrupt:
            q.control('stop')
    else:
        q.control(args.command,getattr(args,'target',''),getattr(args,'priority',None))


if __name__=='__main__':
    main()
