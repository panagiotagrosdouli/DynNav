"""Single-host durable queue. SQLite transactions fence every claim and update."""
import contextlib
import datetime as dt
import hashlib
import json
import re
import sqlite3
import time
import uuid
from pathlib import PurePosixPath


def encoded(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def overlap(a, b):
    return any(x == y or x.startswith(y + '/') or y.startswith(x + '/') for x in a for y in b)


def safe_path(value):
    return (isinstance(value, str) and value != '.' and not value.startswith(('/', '-'))
            and '\\' not in value and str(PurePosixPath(value)) == value
            and all(p not in ('..', '.', '.git') for p in PurePosixPath(value).parts)
            and bool(PurePosixPath(value).parts))


class Store:
    def __init__(self, path, config, clock=time.time):
        self.path, self.config, self.clock = str(path), config, clock
        with self.tx() as c:
            c.execute('CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY, paused INTEGER NOT NULL DEFAULT 0)')
            c.execute('CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER NOT NULL)')
            c.execute('INSERT OR IGNORE INTO control VALUES(1,0)')
            c.execute('''CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES agents(id),
              spec TEXT NOT NULL, fingerprint TEXT UNIQUE NOT NULL, priority INTEGER NOT NULL, state TEXT NOT NULL,
              attempts INTEGER NOT NULL DEFAULT 0, available REAL NOT NULL, lease TEXT, expires REAL,
              heartbeat REAL, checkpoint TEXT, result TEXT, cancel INTEGER NOT NULL DEFAULT 0)''')
            c.execute('''CREATE TABLE IF NOT EXISTS runs(token TEXT PRIMARY KEY, task TEXT REFERENCES tasks(id),
              agent TEXT NOT NULL, started REAL NOT NULL, reserved INTEGER NOT NULL, ended REAL, outcome TEXT)''')
            c.execute('CREATE TABLE IF NOT EXISTS monitoring(id INTEGER PRIMARY KEY CHECK(id=1), snapshot TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, at REAL NOT NULL, task TEXT, event TEXT NOT NULL, detail TEXT NOT NULL)')
            c.executemany('INSERT OR IGNORE INTO agents(id) VALUES(?)', [(a,) for a in config['agents']])

    @contextlib.contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON')
            c.execute('PRAGMA journal_mode=WAL')
            c.execute('PRAGMA synchronous=FULL')
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def event(self, c, task, event, detail=None):
        c.execute('INSERT INTO events(at,task,event,detail) VALUES(?,?,?,?)',
                  (self.clock(), task, event, encoded(detail)))

    def enqueue(self, spec):
        required = {'id','agent','sha','kind','paths','test_dir','pattern','prompt','depends','timeout','priority','max_attempts','api_cost_cents'}
        if set(spec) != required or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', spec['id']):
            raise ValueError('invalid task schema/id')
        agent = self.config['agents'].get(spec['agent'])
        if not agent or not re.fullmatch(r'[0-9a-f]{40}', spec['sha']):
            raise ValueError('unknown agent or unpinned revision')
        if spec['kind'] not in ('check','codex-local') or (spec['kind']=='codex-local' and not self.config['allow_local_codex']):
            raise ValueError('worker backend not authorized')
        if type(spec['api_cost_cents']) is not int or spec['api_cost_cents'] != 0:
            raise ValueError('paid execution disabled; zero API budget')
        if (type(spec['timeout']) is not int or not 1 <= spec['timeout'] <= agent['max_seconds']
                or type(spec['max_attempts']) is not int or not 1 <= spec['max_attempts'] <= 3
                or type(spec['priority']) is not int or not 0 <= spec['priority'] <= 100):
            raise ValueError('invalid task limits')
        if (not isinstance(spec['paths'],list) or not spec['paths'] or not all(safe_path(p) for p in spec['paths'])
                or not all(any(p == r or p.startswith(r+'/') for r in agent['paths']) for p in spec['paths'])
                or not safe_path(spec['test_dir']) or not re.fullmatch(r'test_[A-Za-z0-9_*]+\.py',spec['pattern'])
                or not isinstance(spec['prompt'],str) or not 1 <= len(spec['prompt']) <= 16000
                or not isinstance(spec['depends'],list) or not all(isinstance(d,str) for d in spec['depends'])):
            raise ValueError('invalid or out-of-scope task')
        key = hashlib.sha256(encoded({k:v for k,v in spec.items() if k not in ('id','priority')}).encode()).hexdigest()
        with self.tx() as c:
            old = c.execute('SELECT spec FROM tasks WHERE id=?',(spec['id'],)).fetchone()
            if old:
                if old['spec'] != encoded(spec): raise ValueError('task id already bound')
                return False
            if any(not c.execute('SELECT 1 FROM tasks WHERE id=?',(d,)).fetchone() for d in spec['depends']):
                raise ValueError('dependency must already exist')
            if c.execute('SELECT 1 FROM tasks WHERE fingerprint=?',(key,)).fetchone():
                raise ValueError('duplicate task')
            c.execute('INSERT INTO tasks(id,agent,spec,fingerprint,priority,state,available) VALUES(?,?,?,?,?,\'queued\',?)',
                      (spec['id'],spec['agent'],encoded(spec),key,spec['priority'],self.clock()))
            self.event(c,spec['id'],'queued')
            return True

    def expire(self,c):
        for r in c.execute("SELECT id FROM tasks WHERE state='running' AND expires<=?",(self.clock(),)).fetchall():
            c.execute("UPDATE tasks SET state='orphaned' WHERE id=?",(r['id'],))
            self.event(c,r['id'],'orphaned','Worker may still exist; verified recovery required')

    def claim(self):
        now=self.clock()
        with self.tx() as c:
            self.expire(c)
            active=c.execute("SELECT * FROM tasks WHERE state IN ('running','orphaned')").fetchall()
            if c.execute('SELECT stopped FROM control').fetchone()[0] or len(active)>=self.config['max_workers']:
                return None
            for row in c.execute("SELECT t.* FROM tasks t JOIN agents a ON t.agent=a.id WHERE t.state='queued' AND a.paused=0 AND t.available<=? ORDER BY t.priority DESC,t.id",(now,)):
                s=json.loads(row['spec'])
                if any(r['agent']==s['agent'] or overlap(s['paths'],json.loads(r['spec'])['paths']) for r in active): continue
                if any(c.execute('SELECT state FROM tasks WHERE id=?',(d,)).fetchone()[0]!='succeeded' for d in s['depends']): continue
                day=dt.datetime.fromtimestamp(now,dt.timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
                limits=self.config['agents'][s['agent']]
                # Charge full reservation to every UTC day/month it can overlap.
                for since,until,limit in [(day.timestamp(),(day+dt.timedelta(days=1)).timestamp(),limits['daily_seconds']),
                    (day.replace(day=1).timestamp(),(day.replace(day=28)+dt.timedelta(days=4)).replace(day=1).timestamp(),limits['monthly_seconds'])]:
                    total=c.execute('SELECT COALESCE(SUM(reserved),0) FROM runs WHERE agent=? AND started<? AND started+reserved>?',(s['agent'],until,since)).fetchone()[0]
                    if total+s['timeout']>limit: break
                    if now+s['timeout']>until: break  # defer across accounting boundary
                else:
                    token=uuid.uuid4().hex
                    c.execute("UPDATE tasks SET state='running',attempts=attempts+1,lease=?,expires=?,heartbeat=?,checkpoint=NULL,result=NULL,cancel=0 WHERE id=?",(token,now+self.config['lease_seconds'],now,s['id']))
                    c.execute('INSERT INTO runs(token,task,agent,started,reserved) VALUES(?,?,?,?,?)',(token,s['id'],s['agent'],now,s['timeout']))
                    self.event(c,s['id'],'claimed',{'attempt':row['attempts']+1})
                    return s,token,row['attempts']+1
            return None

    def heartbeat(self, task, token, checkpoint):
        with self.tx() as c:
            self.expire(c)
            if c.execute('SELECT stopped FROM control').fetchone()[0]: return False
            now=self.clock()
            n=c.execute("UPDATE tasks SET heartbeat=?,expires=?,checkpoint=? WHERE id=? AND lease=? AND state='running' AND cancel=0",(now,now+self.config['lease_seconds'],encoded(checkpoint),task,token)).rowcount
            return n==1

    def finish(self, task, token, ok, result):
        with self.tx() as c:
            self.expire(c)
            r=c.execute("SELECT * FROM tasks WHERE id=? AND lease=? AND state='running'",(task,token)).fetchone()
            if not r: return False
            s=json.loads(r['spec']); now=self.clock()
            stopped=c.execute('SELECT stopped FROM control').fetchone()[0] or r['cancel']
            state='succeeded' if ok and not stopped else ('queued' if not stopped and r['attempts']<s['max_attempts'] else 'failed')
            c.execute('UPDATE tasks SET state=?,available=?,lease=NULL,expires=NULL,result=? WHERE id=?',(state,now+min(300,2**r['attempts']),encoded(result),task))
            c.execute('UPDATE runs SET ended=?,outcome=? WHERE token=?',(now,state,token))
            self.event(c,task,state,result)
            return True

    def control(self, action, target=None, value=None):
        with self.tx() as c:
            self.expire(c)
            if action in ('stop','resume-all'):
                c.execute('UPDATE control SET stopped=?',(int(action=='stop'),))
                if action=='stop': c.execute("UPDATE tasks SET cancel=1 WHERE state='running'")
            elif action in ('pause','resume'):
                if c.execute('UPDATE agents SET paused=? WHERE id=?',(int(action=='pause'),target)).rowcount!=1: raise ValueError('unknown agent')
            elif action=='priority' and type(value) is int and 0<=value<=100:
                if c.execute("UPDATE tasks SET priority=? WHERE id=? AND state='queued'",(value,target)).rowcount!=1: raise ValueError('task not queued')
            elif action=='retry':
                if c.execute("UPDATE tasks SET state='queued',available=? WHERE id=? AND state='failed' AND attempts<json_extract(spec,'$.max_attempts')",(self.clock(),target)).rowcount!=1: raise ValueError('not retryable or attempts exhausted')
            elif action=='recover' and value=='verified-process-exited':
                r=c.execute("SELECT lease FROM tasks WHERE id=? AND state='orphaned'",(target,)).fetchone()
                if not r: raise ValueError('not orphaned')
                c.execute("UPDATE runs SET ended=?,outcome='orphaned' WHERE token=?",(self.clock(),r['lease']))
                c.execute("UPDATE tasks SET state=CASE WHEN attempts<json_extract(spec,'$.max_attempts') THEN 'queued' ELSE 'failed' END,available=?,lease=NULL,expires=NULL WHERE id=?",(self.clock(),target))
            else: raise ValueError('unsupported control')
            self.event(c,target,'control:'+action)

    def publication_task(self,task):
        with self.tx() as c:
            row=c.execute("SELECT spec,state,checkpoint,result FROM tasks WHERE id=?",(task,)).fetchone()
            if not row or row['state']!='succeeded': raise ValueError('task has no successful local result')
            return {k:json.loads(row[k]) for k in ('spec','checkpoint','result')}

    def record_publication(self,task,result):
        with self.tx() as c:
            self.event(c,task,'github-publication',result)

    def record_monitor(self,snapshot):
        with self.tx() as c:
            c.execute('INSERT INTO monitoring VALUES(1,?) ON CONFLICT(id) DO UPDATE SET snapshot=excluded.snapshot',(encoded(snapshot),))
            self.event(c,None,'github-monitor',{'observed_at':snapshot.get('observed_at')})

    def status(self):
        with self.tx() as c:
            self.expire(c)
            agents=[dict(r) for r in c.execute('SELECT * FROM agents ORDER BY id')]
            for a in agents:
                policy=self.config['agents'][a['id']]
                a.update({k:policy[k] for k in ('role','branch','daily_seconds','monthly_seconds','acceptance')})
            tasks=[]
            for row in c.execute('SELECT id,agent,spec,priority,state,attempts,heartbeat,checkpoint,result FROM tasks ORDER BY id'):
                t=dict(row); s=json.loads(t.pop('spec')); t.update(sha=s['sha'],depends=s['depends'],kind=s['kind'])
                for k in ('checkpoint','result'): t[k]=json.loads(t[k]) if t[k] else None
                tasks.append(t)
            monitor=c.execute('SELECT snapshot FROM monitoring WHERE id=1').fetchone()
            return {'github':json.loads(monitor[0]) if monitor else None,'stopped':bool(c.execute('SELECT stopped FROM control').fetchone()[0]),'agents':agents,'tasks':tasks,
                    'runs':[dict(r) for r in c.execute('SELECT task,agent,started,reserved,ended,outcome FROM runs ORDER BY started')],
                    'events':[dict(r) for r in c.execute('SELECT * FROM events ORDER BY seq DESC LIMIT 100')],
                    'paid_api_cost_cents':0,'paid_api_calls':0,'local_model_usage':None,'host_electricity_cost':None}
