"""Loopback authenticated operational dashboard; no credentials or log bodies served."""
import argparse
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from runtime import Queue

HTML='''<!doctype html><meta charset=utf-8><title>DynNav Orchestrator</title><h1>DynNav — actual execution state</h1><p>Local runtime only. Unknown cost or scientific validation is not zero or passed.</p><button id="refresh">Refresh</button><button id="stop">Emergency stop</button><fieldset><legend>Operator control</legend><select id="action"><option>pause</option><option>resume</option><option>resume-all</option><option>retry</option><option>priority</option></select><label>Agent ID or task ID <input id="value"></label><label>Priority <input id="priority" type="number" min="0" max="4" value="1"></label><button id="apply">Apply</button></fieldset><pre id="out"></pre><script>const token=prompt('Operator token');async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2)}document.getElementById('refresh').onclick=()=>api('/status');document.getElementById('stop').onclick=()=>{if(confirm('Stop all workers?'))api('/control',{action:'stop'})};document.getElementById('apply').onclick=()=>{const action=document.getElementById('action').value;const value=document.getElementById('value').value;api('/control',{action,value:['pause','resume'].includes(action)?Number(value):value,priority:Number(document.getElementById('priority').value)})};api('/status');</script>'''


def handler(q,token,github_snapshot=None):
    if not token or len(token)<32: raise ValueError('dashboard token must be at least 32 characters')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,data,content='application/json'):
            body=json.dumps(data).encode() if content=='application/json' else data.encode()
            self.send_response(status); self.send_header('Content-Type',content); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)
        def auth(self): return hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode())
        def do_GET(self):
            if self.path=='/': return self.reply(200,HTML,'text/html; charset=utf-8')
            if not self.auth(): return self.reply(401,{'error':'unauthorized'})
            if self.path=='/status':
                state=q.snapshot(); state['github']={'status':'not_observed'}
                if github_snapshot and github_snapshot.is_file():
                    try:
                        if github_snapshot.stat().st_size>8_000_000: raise ValueError('oversized')
                        state['github']=json.loads(github_snapshot.read_text())
                    except (OSError,ValueError): state['github']={'status':'unavailable'}
                return self.reply(200,state)
            self.reply(404,{'error':'not found'})
        def do_POST(self):
            if not self.auth(): return self.reply(401,{'error':'unauthorized'})
            if self.path!='/control': return self.reply(404,{'error':'not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096: raise ValueError('invalid body size')
                data=json.loads(self.rfile.read(n)); action=data['action']
                if action not in ('stop','resume-all','pause','resume','retry','priority'): raise ValueError('unsupported control')
                q.control(action,data.get('value'),data.get('priority')); self.reply(200,{'ok':True})
            except (ValueError,TypeError,KeyError): self.reply(400,{'error':'invalid control'})
    return Handler

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--db',type=Path,required=True); p.add_argument('--port',type=int,default=8765); p.add_argument('--github-snapshot',type=Path); a=p.parse_args(); ThreadingHTTPServer(('127.0.0.1',a.port),handler(Queue(a.db),os.environ.get('DYNNAV_DASHBOARD_TOKEN'),a.github_snapshot)).serve_forever()
