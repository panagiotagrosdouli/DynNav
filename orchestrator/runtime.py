"""Single-host durable task runtime. Only trusted, zero-network builtins execute."""
import argparse
import concurrent.futures
import contextlib
import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import time
import uuid

ROLES = (
    ('01','Mathematics and Core Science','scientific-core'),
    ('02','Artificial Intelligence and Advanced Research','advanced-ai'),
    ('03','ROS 2, Nav2 and Robotics','robotics-integration'),
    ('04','Documentation and Repository Audit','documentation-audit'),
    ('05','Websites and Deployments','web-ecosystem'),
    ('06','Authentic Data and Scientific Experiments','real-data-experiments'),
    ('07','Testing, Security and Quality Assurance','quality-security'),
    ('08','Scientific Publications and Novelty','scientific-publications'),
    ('09','Hardware, CAD, Electronics and Firmware','hardware-engineering'),
    ('10','Performance Optimization','performance-optimization'),
    ('11','Simulation and Digital Twins','simulation-digital-twins'),
    ('12','Master Coordinator and Integration','master-integration'),
)
REPO = 'panagiotagrosdouli/DynNav'
SCHEMA = '''
CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY, role TEXT NOT NULL, branch TEXT NOT NULL, paused INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES agents(id), kind TEXT NOT NULL, payload TEXT NOT NULL, priority INTEGER NOT NULL, scope TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 2, available REAL NOT NULL DEFAULT 0, token TEXT, expiry REAL, heartbeat REAL, checkpoint TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS deps(task TEXT REFERENCES tasks(id), prerequisite TEXT REFERENCES tasks(id), PRIMARY KEY(task,prerequisite));
CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, ts REAL NOT NULL, task TEXT, event TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS controls(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER NOT NULL);
INSERT OR IGNORE INTO controls VALUES(1,0);
'''

class Queue:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with contextlib.closing(self.connect()) as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.executescript(SCHEMA)
            db.executemany('INSERT OR IGNORE INTO agents(id,role,branch) VALUES(?,?,?)', [(i,r,'ultimate/agent-'+i+'-'+b) for i,r,b in ROLES])

    def connect(self):
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        return db

    @contextlib.contextmanager
    def tx(self):
        with contextlib.closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    @staticmethod
    def event(db, task, event, detail=''):
        db.execute('INSERT INTO events(ts,task,event,detail) VALUES(?,?,?,?)',(time.time(),task,event,detail))

    def submit(self, id, agent, kind, payload, priority=10, scope='repository-write', deps=()):
        if kind not in ('sha256','manifest_audit') or not isinstance(payload,dict) or not id or not scope:
            raise ValueError('unsupported task')
        # Only known, already-submitted prerequisites; cycles cannot be inserted.
        with self.tx() as db:
            db.execute('INSERT INTO tasks(id,agent,kind,payload,priority,scope) VALUES(?,?,?,?,?,?)',(id,agent,kind,json.dumps(payload),priority,scope))
            db.executemany('INSERT INTO deps VALUES(?,?)',[(id,d) for d in deps])
            if id in deps:
                raise ValueError('self dependency')
            self.event(db,id,'submitted')

    def claim(self, lease=30, max_workers=2):
        if lease <= 0 or max_workers < 1:
            raise ValueError('invalid limits')
        with self.tx() as db:
            now=time.time()
            # Expiry quarantines work; it does not prove that the old worker died.
            expired=db.execute("SELECT id FROM tasks WHERE status='running' AND expiry<=?",(now,)).fetchall()
            for row in expired:
                db.execute("UPDATE tasks SET status='quarantined' WHERE id=?",(row['id'],))
                self.event(db,row['id'],'lease_expired')
            if db.execute('SELECT stopped FROM controls').fetchone()[0]: return None
            if db.execute("SELECT count(*) FROM tasks WHERE status IN ('running','quarantined')").fetchone()[0]>=max_workers: return None
            row=db.execute('''SELECT t.* FROM tasks t JOIN agents a ON a.id=t.agent
              WHERE t.status='queued' AND a.paused=0 AND t.available<=? AND t.attempts<t.max_attempts
              AND NOT EXISTS(SELECT 1 FROM tasks x WHERE x.status IN ('running','quarantined') AND (x.agent=t.agent OR x.scope=t.scope))
              AND NOT EXISTS(SELECT 1 FROM deps d JOIN tasks p ON p.id=d.prerequisite WHERE d.task=t.id AND p.status!='done')
              ORDER BY t.priority,t.id LIMIT 1''',(now,)).fetchone()
            if not row: return None
            token=uuid.uuid4().hex
            db.execute("UPDATE tasks SET status='running',attempts=attempts+1,token=?,heartbeat=?,expiry=? WHERE id=?",(token,now,now+lease,row['id']))
            self.event(db,row['id'],'claimed',token)
            return dict(db.execute('SELECT * FROM tasks WHERE id=?',(row['id'],)).fetchone())

    def heartbeat(self,id,token,checkpoint=None,lease=30):
        if lease<=0: raise ValueError('invalid lease')
        with self.tx() as db:
            now=time.time()
            return db.execute("UPDATE tasks SET heartbeat=?,expiry=?,checkpoint=COALESCE(?,checkpoint) WHERE id=? AND token=? AND status='running' AND expiry>? AND (SELECT stopped FROM controls)=0",(now,now+lease,checkpoint,id,token,now)).rowcount==1

    def finish(self,id,token,success,result):
        with self.tx() as db:
            now=time.time()
            row=db.execute("SELECT * FROM tasks WHERE id=? AND token=? AND status='running' AND expiry>?",(id,token,now)).fetchone()
            if not row or db.execute('SELECT stopped FROM controls').fetchone()[0]: return False
            status='done' if success else ('queued' if row['attempts']<row['max_attempts'] else 'failed')
            db.execute('UPDATE tasks SET status=?,result=?,available=?,token=NULL,expiry=NULL WHERE id=?',(status,json.dumps(result),now+min(60,2**row['attempts']),id))
            self.event(db,id,status)
            return True

    def recover(self,id,confirmed_dead=False):
        if not confirmed_dead: raise ValueError('operator must verify prior worker stopped')
        with self.tx() as db:
            row=db.execute("SELECT * FROM tasks WHERE id=? AND status='quarantined'",(id,)).fetchone()
            if not row: raise ValueError('not quarantined')
            status='queued' if row['attempts']<row['max_attempts'] else 'failed'
            db.execute('UPDATE tasks SET status=?,token=NULL,expiry=NULL WHERE id=?',(status,id))
            self.event(db,id,'operator_recovered',status)

    def pause(self,agent,paused=True):
        with self.tx() as db:
            if db.execute('UPDATE agents SET paused=? WHERE id=?',(int(paused),agent)).rowcount!=1: raise ValueError('unknown agent')
            self.event(db,None,'agent_pause',agent+':'+str(paused))

    def stop(self,stopped=True):
        with self.tx() as db:
            db.execute('UPDATE controls SET stopped=?',(int(stopped),))
            if stopped: db.execute("UPDATE tasks SET status='quarantined' WHERE status='running'")
            self.event(db,None,'global_stop',str(stopped))

    def snapshot(self):
        with contextlib.closing(self.connect()) as db:
            db.execute('BEGIN')
            return {'agents':[dict(r) for r in db.execute('SELECT * FROM agents ORDER BY id')], 'tasks':[dict(r) for r in db.execute('SELECT id,agent,kind,scope,priority,status,attempts,heartbeat,checkpoint,result FROM tasks ORDER BY id')], 'stopped':bool(db.execute('SELECT stopped FROM controls').fetchone()[0]), 'events':[dict(r) for r in db.execute('SELECT seq,ts,task,event FROM events ORDER BY seq DESC LIMIT 100')], 'paid_calls':0,'incremental_api_cost_usd':0,'backend':'local builtins only'}


def execute(q,job,root):
    """Fixed handlers, no arbitrary command execution; private attempt directory."""
    id,token=job['id'],job['token']
    work=Path(root)/job['agent']/token
    work.mkdir(parents=True,exist_ok=False)
    try:
        p=json.loads(job['payload'])
        if not q.heartbeat(id,token,'started'): return False
        if job['kind']=='sha256':
            data=p['text'].encode('utf-8')
            if len(data)>1000000: raise ValueError('input too large')
            result={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
        elif job['kind']=='manifest_audit':
            paths=p['paths']
            if not isinstance(paths,list) or len(paths)>10000 or not all(isinstance(s,str) for s in paths): raise ValueError('invalid paths')
            result={'entries':len(paths),'unique':len(set(paths)),'duplicates':len(paths)-len(set(paths)),'scope':'supplied manifest only'}
            if result['duplicates']: raise ValueError('duplicate paths')
        else: raise ValueError('unknown kind')
        (work/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        return q.finish(id,token,True,result)
    except Exception as exc:
        return q.finish(id,token,False,{'error_type':type(exc).__name__})


def run(q,root,workers=2,once=False):
    if not 1<=workers<=4: raise ValueError('workers must be 1..4')
    halted=False
    def stop_signal(*_):
        nonlocal halted
        halted=True
    old={s:signal.signal(s,stop_signal) for s in (signal.SIGINT,signal.SIGTERM)}
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            while not halted:
                jobs=[]
                for _ in range(workers):
                    job=q.claim(max_workers=workers)
                    if job: jobs.append(pool.submit(execute,q,job,root))
                for f in jobs: f.result()
                if once or q.snapshot()['stopped']: break
                if not jobs: time.sleep(2)
    finally:
        for s,h in old.items(): signal.signal(s,h)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--workspace',default='workspaces'); p.add_argument('action',choices=['init','status','submit','run','once','stop','resume','pause','unpause','recover']); p.add_argument('--id'); p.add_argument('--agent'); p.add_argument('--kind',choices=['sha256','manifest_audit']); p.add_argument('--payload',default='{}'); p.add_argument('--scope',default='repository-write'); p.add_argument('--priority',type=int,default=10); p.add_argument('--deps',nargs='*',default=[]); p.add_argument('--workers',type=int,default=2); p.add_argument('--confirmed-dead',action='store_true'); a=p.parse_args(); q=Queue(a.db)
    if a.action=='submit': q.submit(a.id,a.agent,a.kind,json.loads(a.payload),a.priority,a.scope,a.deps)
    elif a.action in ('run','once'): run(q,a.workspace,a.workers,a.action=='once')
    elif a.action in ('stop','resume'): q.stop(a.action=='stop')
    elif a.action in ('pause','unpause'): q.pause(a.agent,a.action=='pause')
    elif a.action=='recover': q.recover(a.id,a.confirmed_dead)
    print(json.dumps(q.snapshot(),indent=2))

if __name__=='__main__': main()
