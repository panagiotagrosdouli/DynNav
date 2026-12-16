"""Operator CLI and authenticated loopback status/control API."""
import argparse
import hmac
import json
import os
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .core import Store
from .worker import supervise
from .github_gate import GitHub
from .coding import build as build_coding

PAGE = '''<!doctype html><meta charset="utf-8"><title>DynNav runtime</title>
<style>body{font:16px system-ui;max-width:1000px;margin:2em auto;padding:1em}pre{white-space:pre-wrap}input,button{padding:.5em}</style>
<h1>DynNav runtime</h1><p>Live database only. No simulated agent activity.</p>
<label>Operator token <input type="password" id="token" autocomplete="off"></label>
<button onclick="refresh()">Refresh</button><button onclick="control('stop')">Stop all</button>
<button onclick="control('resume-all')">Resume scheduler</button>
<label>Agent ID <input type="number" id="agent" min="1" max="12" value="1"></label>
<button onclick="control('pause')">Pause agent</button><button onclick="control('resume')">Resume agent</button>
<label>Task ID <input id="task"></label><label>Priority <input type="number" id="priority" value="0"></label>
<button onclick="control('priority')">Set priority</button><button onclick="control('restart')">Restart failed task as new attempt series</button><pre id="out"></pre>
<script>async function call(path,body){let r=await fetch(path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+document.getElementById('token').value,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,cache:'no-store'});document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2)}function refresh(){call('/status')}function control(action){call('/control',{action,agent:Number(document.getElementById('agent').value),task:document.getElementById('task').value,priority:Number(document.getElementById('priority').value)})}</script>'''


def handler(store, token):
    if len(token)<32:
        raise ValueError('operator token must have at least 32 characters')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def reply(self,status,data,mime='application/json'):
            self.send_response(status)
            self.send_header('Content-Type',mime)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers(); self.wfile.write(data)
        def emit(self,status,data):
            self.reply(status,json.dumps(data).encode())
        def authorized(self):
            return hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode())
        def do_GET(self):
            if self.path=='/':
                self.reply(200,PAGE.encode(),'text/html; charset=utf-8'); return
            if not self.authorized():
                self.emit(401,{'error':'unauthorized'}); return
            if self.path=='/status': self.emit(200,store.snapshot())
            else: self.emit(404,{'error':'not found'})
        def do_POST(self):
            if not self.authorized():
                self.emit(401,{'error':'unauthorized'}); return
            if self.path!='/control':
                self.emit(404,{'error':'not found'}); return
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096: raise ValueError('invalid body length')
                self.connection.settimeout(5)
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict): raise ValueError('invalid body')
                store.control(**data)
                self.emit(200,store.snapshot())
            except (ValueError,TypeError,OSError):
                self.emit(400,{'error':'invalid control'})
    return Handler


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='runtime/queue.db')
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--daily',type=int,default=7200)
    p.add_argument('--monthly',type=int,default=72000)
    p.add_argument('--agent-daily',type=int,default=3600)
    sub=p.add_subparsers(dest='op',required=True)
    sub.add_parser('init'); sub.add_parser('status')
    e=sub.add_parser('enqueue'); e.add_argument('spec',type=Path); e.add_argument('--priority',type=int,default=0); e.add_argument('--after',nargs='*',default=[])
    ai=sub.add_parser('enqueue-local-codex'); ai.add_argument('spec',type=Path); ai.add_argument('task',type=Path); ai.add_argument('verification',type=Path); ai.add_argument('--model',required=True); ai.add_argument('--confirm-local-only',action='store_true',required=True)
    r=sub.add_parser('run'); r.add_argument('--root',default='runtime/workspaces'); r.add_argument('--once',action='store_true')
    d=sub.add_parser('dashboard'); d.add_argument('--port',type=int,default=8765)
    c=sub.add_parser('control'); c.add_argument('action'); c.add_argument('--agent',type=int); c.add_argument('--task'); c.add_argument('--priority',type=int)
    q=sub.add_parser('reconcile'); q.add_argument('task'); q.add_argument('--verified-worker-stopped',action='store_true',required=True)
    g=sub.add_parser('github-inspect'); g.add_argument('number',type=int,nargs='?')
    m=sub.add_parser('github-merge'); m.add_argument('number',type=int); m.add_argument('receipt',type=Path); m.add_argument('checks',type=Path); m.add_argument('--enable-merge',action='store_true',required=True)
    a=p.parse_args()
    if a.op.startswith('github-'):
        gh=GitHub(os.environ.get('DYNNAV_COORDINATOR_TOKEN'))
        if a.op=='github-inspect': result=gh.inspect(a.number) if a.number else gh.discover()
        else: result=gh.merge(a.number,json.loads(a.receipt.read_text()),json.loads(a.checks.read_text()),enabled=a.enable_merge)
        print(json.dumps(result,indent=2)); return
    Path(a.db).parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=Store(a.db,workers=a.workers,daily=a.daily,monthly=a.monthly,agent_daily=a.agent_daily)
    if a.op=='enqueue': s.enqueue(json.loads(a.spec.read_text()),a.priority,a.after)
    elif a.op=='enqueue-local-codex':
        spec=json.loads(a.spec.read_text())
        s.enqueue(build_coding(spec,a.task.read_text(),a.model,json.loads(a.verification.read_text()),s.prompt(spec['agent'])))
    elif a.op=='control': s.control(a.action,a.agent,a.task,a.priority)
    elif a.op=='reconcile': s.reconcile(a.task)
    elif a.op=='run':
        stop=threading.Event()
        for sig in (signal.SIGTERM,signal.SIGINT): signal.signal(sig,lambda *_:stop.set())
        supervise(s,a.root,stop,once=a.once)
    elif a.op=='dashboard':
        token=os.environ.get('DYNNAV_OPERATOR_TOKEN','')
        with ThreadingHTTPServer(('127.0.0.1',a.port),handler(s,token)) as server: server.serve_forever()
    print(json.dumps(s.snapshot(),indent=2))


if __name__=='__main__':
    main()
