"""SQLite transactions, leased claims, fencing and durable audit history (single host)."""
import contextlib
import json
import sqlite3
import time
import uuid
from pathlib import Path
from .config import ROLES

SCHEMA = """
CREATE TABLE IF NOT EXISTS policy(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY, paused INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER NOT NULL);
INSERT OR IGNORE INTO control VALUES(1,0);
CREATE TABLE IF NOT EXISTS tasks(
 id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES agents(id), kind TEXT NOT NULL,
 payload TEXT NOT NULL, resource TEXT NOT NULL, priority INTEGER NOT NULL,
 state TEXT NOT NULL DEFAULT 'queued', attempts INTEGER NOT NULL DEFAULT 0,
 max_attempts INTEGER NOT NULL, ready REAL NOT NULL, lease REAL, token TEXT,
 worker TEXT, heartbeat REAL, checkpoint TEXT, result TEXT, created REAL NOT NULL, cancelled INTEGER NOT NULL DEFAULT 0,
 timeout INTEGER NOT NULL, cost_cents INTEGER NOT NULL CHECK(cost_cents>=0));
CREATE TABLE IF NOT EXISTS deps(task TEXT REFERENCES tasks(id), parent TEXT REFERENCES tasks(id), PRIMARY KEY(task,parent));
CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, at REAL NOT NULL, task TEXT, event TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reservations(token TEXT PRIMARY KEY, agent TEXT, at REAL, cents INTEGER);
CREATE TABLE IF NOT EXISTS pulls(number INTEGER PRIMARY KEY, observed REAL NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS api_usage(at REAL NOT NULL, requests INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS observations(name TEXT PRIMARY KEY, observed REAL NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quarantines(task TEXT PRIMARY KEY REFERENCES tasks(id), agent TEXT NOT NULL, resource TEXT NOT NULL, at REAL NOT NULL, reason TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS one_agent ON tasks(agent) WHERE state='running';
CREATE UNIQUE INDEX IF NOT EXISTS one_resource ON tasks(resource) WHERE state='running';
"""

def _validate_lease(lease):
    # A closed numeric interval rejects NaN/Inf without converting enormous
    # integers to floats, and bool must not be interpreted as a duration.
    if type(lease) not in (int, float) or not 1 <= lease <= 300:
        raise ValueError("Invalid lease")


class Queue:
    def __init__(self, path, *, workers=2, daily_cents=0, monthly_cents=0, agent_budgets=None, clock=time.time):
        if any(type(n) is not int for n in (workers,daily_cents,monthly_cents)) or not 1 <= workers <= 12 or min(daily_cents, monthly_cents) < 0:
            raise ValueError("Invalid resource limits")
        self.agent_budgets={a:r.budget_cents for a,r in ROLES.items()}
        if agent_budgets is not None:
            if not isinstance(agent_budgets,dict) or any(a not in ROLES or type(v) is not int or v<0 for a,v in agent_budgets.items()): raise ValueError("Invalid agent budget")
            self.agent_budgets.update(agent_budgets)
        self.path, self.workers, self.daily, self.monthly, self.clock = Path(path), workers, daily_cents, monthly_cents, clock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.tx() as c:
            c.executescript(SCHEMA)
            c.execute("BEGIN IMMEDIATE")
            body=json.dumps([workers,daily_cents,monthly_cents,self.agent_budgets],sort_keys=True)
            c.execute("INSERT OR IGNORE INTO policy VALUES(1,?)",(body,))
            if c.execute("SELECT body FROM policy").fetchone()[0]!=body: raise ValueError("Database resource policy differs")
            c.executemany("INSERT OR IGNORE INTO agents(id) VALUES(?)", [(a,) for a in ROLES])
            # Upgrade only after every old-version process has been stopped.
            # A legacy failed external attempt has no verified containment receipt.
            for r in c.execute("SELECT t.* FROM tasks t WHERE t.kind='codex' AND t.state='failed' AND t.attempts>0 AND NOT EXISTS(SELECT 1 FROM quarantines q WHERE q.task=t.id)").fetchall():
                self.quarantine(c,r,self.clock(),"legacy external failure; containment unverified")
            c.execute("UPDATE tasks SET cancelled=1 WHERE state='running' AND EXISTS(SELECT 1 FROM quarantines q WHERE q.agent=tasks.agent OR q.resource=tasks.resource)")

    @contextlib.contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def event(self, c, task, event, detail=""):
        c.execute("INSERT INTO events(at,task,event,detail) VALUES(?,?,?,?)", (self.clock(), task, event, detail))

    def submit(self, id, agent, kind, payload, resource, *, priority=0, deps=(), attempts=2, timeout=120, cost_cents=0):
        if agent not in ROLES or kind not in {"archive", "git_audit", "codex", "simulation_audit"} or not isinstance(id,str) or not 1<=len(id)<=128 or not isinstance(resource,str) or not 1<=len(resource)<=256 or type(priority) is not int or not isinstance(payload,dict):
            raise ValueError("Invalid task identity or kind")
        if any(type(n) is not int for n in (attempts,timeout,cost_cents)) or not 1 <= attempts <= 5 or not 1 <= timeout <= 3600 or cost_cents < 0:
            raise ValueError("Invalid limits")
        if kind == "simulation_audit":
            from .simulation import validate_binding
            validate_binding(id, agent, resource, cost_cents, payload)
        body = json.dumps(payload, sort_keys=True, allow_nan=False)
        if len(body)>32768: raise ValueError("Task payload too large")
        deps = sorted(set(deps))
        with self.tx() as c:
            old = c.execute("SELECT * FROM tasks WHERE id=?", (id,)).fetchone()
            if old:
                before = [r[0] for r in c.execute("SELECT parent FROM deps WHERE task=? ORDER BY parent", (id,))]
                if (old['agent'],old['kind'],old['payload'],old['resource'],old['max_attempts'],old['timeout'],old['cost_cents'],before) != (agent,kind,body,resource,attempts,timeout,cost_cents,deps):
                    raise ValueError("Task ID already bound to different work")
                return False
            if id in deps or any(not c.execute("SELECT 1 FROM tasks WHERE id=?", (d,)).fetchone() for d in deps):
                raise ValueError("Unknown or cyclic dependency")
            c.execute("INSERT INTO tasks(id,agent,kind,payload,resource,priority,max_attempts,ready,created,timeout,cost_cents) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                      (id,agent,kind,body,resource,priority,attempts,self.clock(),self.clock(),timeout,cost_cents))
            c.executemany("INSERT INTO deps VALUES(?,?)", [(id,d) for d in deps])
            self.event(c,id,"submitted")
            return True

    def quarantine(self,c,r,now,reason):
        c.execute("INSERT OR IGNORE INTO quarantines VALUES(?,?,?,?,?)", (r['id'],r['agent'],r['resource'],now,reason))
        c.execute("UPDATE agents SET paused=1 WHERE id=?",(r['agent'],))
        self.event(c,r['id'],"quarantined",reason)

    def recover(self,c,now):
        # Legacy nonfinite leases could be persisted as NULL by SQLite.
        # Such a row cannot be renewed or completed and must be fenced too.
        for r in c.execute("SELECT * FROM tasks WHERE state='running' AND (lease IS NULL OR lease<=?)", (now,)).fetchall():
            # External agent execution is not safely replayable after uncertain exit.
            state = "queued" if r['kind'] != 'codex' and r['attempts'] < r['max_attempts'] else "failed"
            reason = "missing lease" if r['lease'] is None else "expired lease"
            c.execute("UPDATE tasks SET state=?,token=NULL,lease=NULL,ready=?,result=? WHERE id=?", (state,now+min(60,2**r['attempts']),reason,r['id']))
            self.event(c,r['id'],"lease_expired",state)
            if r['kind']=='codex': self.quarantine(c,r,now,reason+"; external containment unverified")
        # Propagate terminal dependency failures, including chains.
        while True:
            blocked=c.execute("SELECT DISTINCT t.id FROM tasks t JOIN deps d ON d.task=t.id JOIN tasks p ON p.id=d.parent WHERE t.state='queued' AND p.state IN ('failed','blocked')").fetchall()
            if not blocked: break
            for r in blocked:
                c.execute("UPDATE tasks SET state='blocked',result='dependency failed' WHERE id=?", (r[0],))
                self.event(c,r[0],"blocked")

    def claim(self, worker, lease=30):
        _validate_lease(lease)
        with self.tx() as c:
            now=self.clock(); self.recover(c,now)
            # A quarantined external executor can still be alive. Reserve a
            # slot for every unresolved quarantine, not only running leases.
            # Do not silently release capacity without verified containment.
            occupied = c.execute(
                "SELECT (SELECT count(*) FROM tasks WHERE state='running') + "
                "(SELECT count(*) FROM quarantines)"
            ).fetchone()[0]
            if c.execute("SELECT stopped FROM control").fetchone()[0] or occupied>=self.workers: return None
            rows=c.execute("""SELECT t.* FROM tasks t JOIN agents a ON a.id=t.agent WHERE t.state='queued' AND t.ready<=? AND a.paused=0
                AND NOT EXISTS(SELECT 1 FROM tasks r WHERE r.state='running' AND (r.agent=t.agent OR r.resource=t.resource))
                AND NOT EXISTS(SELECT 1 FROM quarantines q WHERE q.agent=t.agent OR q.resource=t.resource)
                AND NOT EXISTS(SELECT 1 FROM deps d JOIN tasks p ON p.id=d.parent WHERE d.task=t.id AND p.state!='done') ORDER BY t.priority DESC,t.created,t.id""", (now,)).fetchall()
            # Rolling windows are deliberately more conservative than calendar-day resets.
            for r in rows:
                cost=r['cost_cents']
                sums=[c.execute("SELECT COALESCE(sum(cents),0) FROM reservations WHERE at>?", (now-w,)).fetchone()[0] for w in (86400,31*86400)]
                per_agent=c.execute("SELECT COALESCE(sum(cents),0) FROM reservations WHERE agent=? AND at>?", (r['agent'],now-31*86400)).fetchone()[0]
                if sums[0]+cost>self.daily or sums[1]+cost>self.monthly or per_agent+cost>self.agent_budgets[r['agent']]: continue
                token=uuid.uuid4().hex
                c.execute("UPDATE tasks SET state='running',cancelled=0,attempts=attempts+1,token=?,worker=?,lease=?,heartbeat=? WHERE id=?", (token,worker,now+lease,now,r['id']))
                c.execute("INSERT INTO reservations VALUES(?,?,?,?)", (token,r['agent'],now,cost))
                self.event(c,r['id'],"claimed",worker)
                return dict(c.execute("SELECT * FROM tasks WHERE id=?", (r['id'],)).fetchone())
            return None

    def heartbeat(self,id,token,checkpoint=None,lease=30):
        _validate_lease(lease)
        with self.tx() as c:
            now=self.clock()
            if c.execute("SELECT stopped FROM control").fetchone()[0]: return False
            return c.execute("UPDATE tasks SET heartbeat=?,lease=?,checkpoint=COALESCE(?,checkpoint) WHERE id=? AND token=? AND state='running' AND cancelled=0 AND lease>? AND agent IN (SELECT id FROM agents WHERE paused=0)", (now,now+lease,checkpoint,id,token,now)).rowcount==1

    def finish(self,id,token,ok,result,*,retry=True,return_state=False):
        with self.tx() as c:
            now=self.clock()
            r=c.execute("SELECT * FROM tasks WHERE id=? AND token=? AND state='running' AND lease>?", (id,token,now)).fetchone()
            if not r: return None if return_state else False
            stopped=c.execute("SELECT stopped FROM control").fetchone()[0]
            paused=c.execute("SELECT paused FROM agents WHERE id=?", (r['agent'],)).fetchone()[0]
            ok=ok and not stopped and not paused and not r['cancelled']
            state='done' if ok else ('queued' if retry and r['kind']!='codex' and r['attempts']<r['max_attempts'] else 'failed')
            c.execute("UPDATE tasks SET state=?,result=?,token=NULL,lease=NULL,ready=? WHERE id=?", (state,json.dumps(result,allow_nan=False),now+min(60,2**r['attempts']),id))
            self.event(c,id,state)
            if not ok and r['kind']=='codex': self.quarantine(c,r,now,"unsuccessful external execution")
            return state if return_state else True

    def control(self,action,target=None,value=None):
        with self.tx() as c:
            if action in ('stop','resume_all'):
                c.execute("UPDATE control SET stopped=?", (action=='stop',))
                if action=='stop': c.execute("UPDATE tasks SET cancelled=1 WHERE state='running'")
            elif action in ('pause','resume','start') and target in ROLES:
                c.execute("UPDATE agents SET paused=? WHERE id=?", (action=='pause',target))
                if action=='pause': c.execute("UPDATE tasks SET cancelled=1 WHERE state='running' AND agent=?",(target,))
            elif action=='priority' and type(value) is int:
                if not c.execute("UPDATE tasks SET priority=? WHERE id=? AND state='queued'", (value,target)).rowcount: raise ValueError("Task not queued")
            elif action=='retry':
                # Explicit operator retry only for idempotent local work; preserve previous events.
                if not c.execute("UPDATE tasks SET state='queued',attempts=0,ready=? WHERE id=? AND state IN ('failed','blocked') AND kind!='codex'", (self.clock(),target)).rowcount: raise ValueError("Task not retryable")
            else: raise ValueError("Unknown control")
            self.event(c,target,"operator:"+action)

    def is_stopped(self):
        with self.tx() as c: return bool(c.execute("SELECT stopped FROM control").fetchone()[0])

    def observe(self,name,body):
        with self.tx() as c:
            c.execute("INSERT INTO observations VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET observed=excluded.observed,body=excluded.body",(name,self.clock(),json.dumps(body,allow_nan=False)))

    def record_pull(self,number,body):
        with self.tx() as c:
            c.execute("INSERT INTO pulls VALUES(?,?,?) ON CONFLICT(number) DO UPDATE SET observed=excluded.observed,body=excluded.body",(number,self.clock(),json.dumps(body,allow_nan=False)))

    def record_api(self,requests):
        with self.tx() as c:
            c.execute("INSERT INTO api_usage VALUES(?,?)",(self.clock(),requests))

    def snapshot(self):
        with self.tx() as c:
            self.recover(c,self.clock())
            return {"stopped":bool(c.execute("SELECT stopped FROM control").fetchone()[0]),
                    "agents":[dict(r)|{"branch":ROLES[r['id']].branch,"responsibility":ROLES[r['id']].responsibility} for r in c.execute("SELECT * FROM agents ORDER BY id")],
                    "tasks":[dict(r) for r in c.execute("SELECT id,agent,kind,resource,priority,state,attempts,worker,heartbeat,checkpoint,result,created,timeout,cost_cents FROM tasks ORDER BY created,id")],
                    "quarantines":[dict(r) for r in c.execute("SELECT * FROM quarantines ORDER BY at,task")],
                    "events":[dict(r) for r in c.execute("SELECT * FROM events ORDER BY seq DESC LIMIT 200")],
                    "observations":[dict(r)|{"body":json.loads(r["body"])} for r in c.execute("SELECT * FROM observations ORDER BY name")],
                    "pulls":[dict(r)|{"body":json.loads(r["body"])} for r in c.execute("SELECT * FROM pulls ORDER BY number")],
                    "github_requests_recorded":c.execute("SELECT COALESCE(sum(requests),0) FROM api_usage").fetchone()[0],
                    "budget_policy":{"daily_cents":self.daily,"monthly_cents":self.monthly,"agent_cents":self.agent_budgets,"workers":self.workers},
                    "reserved_cents":c.execute("SELECT COALESCE(sum(cents),0) FROM reservations").fetchone()[0],"actual_provider_cost_cents":None}
