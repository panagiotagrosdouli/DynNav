"""Loopback-only operational API and minimal UI. No external publication."""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE='''<!doctype html><meta charset="utf-8"><title>DynNav local monitoring</title>
<h1>DynNav local monitoring</h1><p>Live queue records; no inferred remote agent activity.</p>
<label>Operator token <input id="token" type="password" autocomplete="off"></label>
<button id="refresh">Refresh</button><button id="stop">Stop all</button><button id="resume">Resume all</button>
<p><input id="agent" placeholder="Agent 01-12"><input id="task" placeholder="Task ID"><input id="priority" type="number" placeholder="Priority"><button id="pause">Pause agent</button><button id="start">Start/resume agent</button><button id="retry">Restart failed task</button><button id="prioritize">Set priority</button></p>
<pre id="out"></pre><script>
const token=document.getElementById('token'), out=document.getElementById('out');
async function call(action){try{const r=await fetch(action?'/control':'/status',{method:action?'POST':'GET',headers:{Authorization:'Bearer '+token.value,'Content-Type':'application/json'},body:action?JSON.stringify({action,agent:document.getElementById('agent').value,task:document.getElementById('task').value,priority:Number(document.getElementById('priority').value)}):undefined});out.textContent=JSON.stringify(await r.json(),null,2)}catch(e){out.textContent='Unavailable'}}
document.getElementById('refresh').onclick=()=>call();document.getElementById('stop').onclick=()=>call('stop');document.getElementById('resume').onclick=()=>call('resume-all');document.getElementById('pause').onclick=()=>call('pause');document.getElementById('start').onclick=()=>call('resume');document.getElementById('retry').onclick=()=>call('restart');document.getElementById('prioritize').onclick=()=>call('priority');
</script>'''


def handler(q,token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,data,kind='application/json'):
            raw=(json.dumps(data) if kind=='application/json' else data).encode()
            self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(raw)
        def allowed(self):
            return hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode())
        def do_GET(self):
            if self.path=='/': return self.reply(200,PAGE,'text/html; charset=utf-8')
            if not self.allowed(): return self.reply(401,{'error':'unauthorized'})
            if self.path=='/status': return self.reply(200,q.snapshot())
            self.reply(404,{'error':'not found'})
        def do_POST(self):
            if not self.allowed(): return self.reply(401,{'error':'unauthorized'})
            if self.path!='/control': return self.reply(404,{'error':'not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096: raise ValueError('invalid body size')
                data=json.loads(self.rfile.read(n)); q.control(data['action'],data.get('agent'),data.get('task'),data.get('priority'))
            except (ValueError,TypeError,KeyError,AttributeError): return self.reply(400,{'error':'invalid control'})
            self.reply(200,q.snapshot())
    return Handler


def serve(q,port):
    token=os.environ.get('DYNNAV_OPERATOR_TOKEN','')
    if len(token)<32: raise ValueError('set a random operator token of at least 32 characters')
    ThreadingHTTPServer(('127.0.0.1',port),handler(q,token)).serve_forever()
