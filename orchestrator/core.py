"""Single-host durable queue; only trusted local operators may enqueue tasks."""
import contextlib
import json
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from .roles import ROLES


class Queue:
    def __init__(self, path):
        self.path = str(path)
        with self.tx() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY, paused INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, agent TEXT REFERENCES agents(id),
              kind TEXT NOT NULL, payload TEXT NOT NULL, resource TEXT NOT NULL, priority INTEGER NOT NULL,
              cost INTEGER NOT NULL, max_attempts INTEGER NOT NULL, attempts INTEGER DEFAULT 0,
              status TEXT DEFAULT 'queued', token TEXT, expiry REAL, heartbeat REAL, ready REAL DEFAULT 0,
              checkpoint TEXT, result TEXT);
            CREATE TABLE IF NOT EXISTS deps(task TEXT REFERENCES tasks(id), parent TEXT REFERENCES tasks(id),
              PRIMARY KEY(task,parent));
            CREATE TABLE IF NOT EXISTS spend(token TEXT PRIMARY KEY, day TEXT, month TEXT, reserved INTEGER);
            CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, time REAL, task TEXT, event TEXT);
            CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER);
            INSERT OR IGNORE INTO control VALUES(1,0);
            CREATE UNIQUE INDEX IF NOT EXISTS one_agent ON tasks(agent) WHERE status IN ('running','quarantined');
            CREATE UNIQUE INDEX IF NOT EXISTS one_resource ON tasks(resource) WHERE status IN ('running','quarantined');
            ''')
            c.executemany('INSERT OR IGNORE INTO agents(id) VALUES(?)', [(i,) for i in ROLES])

    @contextlib.contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON')
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    @staticmethod
    def log(c, task, event, now=None):
        c.execute('INSERT INTO audit(time,task,event) VALUES(?,?,?)', (time.time() if now is None else now,task,event))

    def add(self, id, agent, kind, payload, resource, priority=10, cost=0, max_attempts=2, deps=()):
        if not all(isinstance(v,str) and v for v in (id,agent,kind,resource)):
            raise ValueError('invalid identifier')
        if kind not in ('audit','github') or (kind=='github' and (agent!='12' or resource!='github-monitor')):
            raise ValueError('unsupported or unauthorized handler')
        if type(cost) is not int or cost<0 or type(max_attempts) is not int or not 1<=max_attempts<=5:
            raise ValueError('invalid budget or retry limit')
        with self.tx() as c:
            c.execute('INSERT INTO tasks(id,agent,kind,payload,resource,priority,cost,max_attempts) VALUES(?,?,?,?,?,?,?,?)',
                      (id,agent,kind,json.dumps(payload),resource,priority,cost,max_attempts))
            for parent in deps:
                if parent==id:
                    raise ValueError('self dependency')
                c.execute('INSERT INTO deps VALUES(?,?)',(id,parent))
            self.log(c,id,'queued')

    def schedule_monitor(self, interval, now=None):
        if interval<300:
            raise ValueError('monitor interval must be at least 300 seconds')
        now=time.time() if now is None else now
        id='monitor-'+str(int(now//interval))
        with self.tx() as c:
            if c.execute('SELECT stopped FROM control').fetchone()[0] or c.execute("SELECT 1 FROM tasks WHERE resource='github-monitor' AND status IN ('queued','running','quarantined')").fetchone():
                return False
            added=c.execute("INSERT OR IGNORE INTO tasks(id,agent,kind,payload,resource,priority,cost,max_attempts) VALUES(?,'12','github','{}','github-monitor',10,0,1)",(id,)).rowcount
            if added:
                self.log(c,id,'scheduled monitor')
            return bool(added)

    def claim(self, *, workers=2, lease=60, daily=0, monthly=0, now=None):
        if any(type(x) is not int or x<0 for x in (daily,monthly)) or workers<1 or lease<=0:
            raise ValueError('invalid limits')
        now = time.time() if now is None else now
        day = datetime.fromtimestamp(now,timezone.utc).date().isoformat()
        with self.tx() as c:
            for row in c.execute("SELECT id FROM tasks WHERE status='running' AND expiry<=?",(now,)).fetchall():
                c.execute("UPDATE tasks SET status='quarantined' WHERE id=?",(row['id'],))
                self.log(c,row['id'],'lease expired; quarantine until old worker proved stopped')
            if c.execute('SELECT stopped FROM control').fetchone()[0]:
                return None
            if c.execute("SELECT count(*) FROM tasks WHERE status IN ('running','quarantined')").fetchone()[0]>=workers:
                return None
            spent = [c.execute(f'SELECT coalesce(sum(reserved),0) FROM spend WHERE {col}=?',(v,)).fetchone()[0]
                     for col,v in [('day',day),('month',day[:7])]]
            rows=c.execute('''SELECT t.* FROM tasks t JOIN agents a ON a.id=t.agent
              WHERE t.status='queued' AND a.paused=0 AND t.ready<=? AND t.attempts<t.max_attempts
              AND NOT EXISTS(SELECT 1 FROM tasks x WHERE x.status IN ('running','quarantined')
                AND (x.agent=t.agent OR x.resource=t.resource))
              AND NOT EXISTS(SELECT 1 FROM deps d JOIN tasks p ON p.id=d.parent
                WHERE d.task=t.id AND p.status!='done') ORDER BY t.priority,t.id''',(now,)).fetchall()
            for row in rows:
                if row['kind']=='github' and c.execute("SELECT 1 FROM audit a JOIN tasks t ON t.id=a.task WHERE t.kind='github' AND a.event='claimed' AND a.time>?",(now-300,)).fetchone():
                    continue
                if spent[0]+row['cost']>daily or spent[1]+row['cost']>monthly:
                    continue
                token=uuid.uuid4().hex
                c.execute("UPDATE tasks SET status='running',token=?,expiry=?,heartbeat=?,attempts=attempts+1 WHERE id=?",
                          (token,now+lease,now,row['id']))
                c.execute('INSERT INTO spend VALUES(?,?,?,?)',(token,day,day[:7],row['cost']))
                self.log(c,row['id'],'claimed',now)
                return dict(row)|{'token':token,'attempts':row['attempts']+1}
        return None

    def heartbeat(self, id, token, lease=60, checkpoint=None):
        now=time.time()
        with self.tx() as c:
            return c.execute("UPDATE tasks SET heartbeat=?,expiry=?,checkpoint=coalesce(?,checkpoint) WHERE id=? AND token=? AND status='running' AND expiry>?",
                             (now,now+lease,checkpoint,id,token,now)).rowcount==1

    def finish(self,id,token,ok,result,now=None):
        now=time.time() if now is None else now
        with self.tx() as c:
            r=c.execute("SELECT * FROM tasks WHERE id=? AND token=? AND status='running' AND expiry>?",(id,token,now)).fetchone()
            if not r:
                return False
            status='done' if ok else ('queued' if r['attempts']<r['max_attempts'] else 'failed')
            c.execute('UPDATE tasks SET status=?,result=?,token=NULL,expiry=NULL,ready=? WHERE id=?',
                      (status,json.dumps(result),now+min(300,2**r['attempts']),id))
            self.log(c,id,status)
            return True

    def quarantine(self,id,token,reason):
        """Keep the resource fenced when process creation has an uncertain outcome."""
        with self.tx() as c:
            changed=c.execute("UPDATE tasks SET status='quarantined' WHERE id=? AND token=? AND status='running'",(id,token)).rowcount
            if changed:
                self.log(c,id,'quarantined: '+reason)
            return bool(changed)

    def recover(self,id,*,worker_confirmed_stopped=False):
        if not worker_confirmed_stopped:
            raise ValueError('old worker termination must be verified')
        with self.tx() as c:
            r=c.execute("SELECT * FROM tasks WHERE id=? AND status='quarantined'",(id,)).fetchone()
            if not r:
                return False
            status='queued' if r['attempts']<r['max_attempts'] else 'failed'
            c.execute('UPDATE tasks SET status=?,token=NULL,expiry=NULL WHERE id=?',(status,id))
            self.log(c,id,'operator-confirmed recovery: '+status)
            return True

    def control(self, action, agent=None, task=None, priority=None):
        with self.tx() as c:
            if action in ('stop','resume-all'):
                c.execute('UPDATE control SET stopped=?',(int(action=='stop'),))
            elif action in ('pause','resume'):
                if c.execute('UPDATE agents SET paused=? WHERE id=?',(int(action=='pause'),agent)).rowcount!=1:
                    raise ValueError('unknown agent')
            elif action=='restart':
                if c.execute("UPDATE tasks SET status='queued',attempts=0,ready=0 WHERE id=? AND status='failed'",(task,)).rowcount!=1:
                    raise ValueError('only failed tasks can restart; quarantine requires recovery')
            elif action=='priority' and type(priority) is int:
                if c.execute("UPDATE tasks SET priority=? WHERE id=? AND status='queued'",(priority,task)).rowcount!=1:
                    raise ValueError('not queued')
            else:
                raise ValueError('unknown action')
            self.log(c,task,action+(' '+agent if agent else ''))

    def snapshot(self):
        with self.tx() as c:
            return dict(stopped=bool(c.execute('SELECT stopped FROM control').fetchone()[0]),
                        agents=[dict(r)|{'role':ROLES[r['id']]['name'],'configured_branch_template':ROLES[r['id']]['branch_template']} for r in c.execute('SELECT * FROM agents ORDER BY id')],
                        tasks=[dict(r) for r in c.execute('SELECT id,agent,kind,resource,priority,status,attempts,heartbeat,expiry,checkpoint,result FROM tasks ORDER BY id')],
                        reserved_micro_usd=c.execute('SELECT coalesce(sum(reserved),0) FROM spend').fetchone()[0],
                        actual_cost_micro_usd=None,
                        audit=[dict(r) for r in c.execute('SELECT * FROM audit ORDER BY seq DESC LIMIT 100')])
