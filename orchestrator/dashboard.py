"""Loopback-only operational dashboard; no CORS, credentials or public admin surface."""
import hmac
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .monitor_status import project_status

HTML='''<!doctype html><meta charset="utf-8"><title>DynNav execution monitor</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:1rem}pre{white-space:pre-wrap;overflow-wrap:anywhere}button,input,select{margin:.3rem;padding:.5rem}th,td{text-align:left;padding:.4rem;border-bottom:1px solid #ccc}</style>
<h1>DynNav execution monitor</h1><p>Local database records only; unmeasured usage and costs remain unknown.</p>
<label>Operator token <input id="token" type="password" autocomplete="off"></label><button id="refresh">Refresh</button>
<p><label>Action <select id="action"><option>start</option><option>pause</option><option>resume</option><option>priority</option><option>retry</option><option>stop</option><option>resume_all</option></select></label><label>Agent / task <input id="target"></label><label>Priority <input id="priority" type="number" value="0"></label><button id="apply">Apply</button></p>
<p id="status" role="status"></p><h2>Agents</h2><table><thead><tr><th>Agent</th><th>Role</th><th>Branch</th><th>Queue status</th></tr></thead><tbody id="agents"></tbody></table><h2>Tasks and audit events</h2><pre id="details"></pre>
<script src="/dashboard.js"></script>'''
JS='''const el=id=>document.getElementById(id);async function req(path,body){const h={Authorization:'Bearer '+el('token').value};if(body){h['Content-Type']='application/json'}const r=await fetch(path,{method:body?'POST':'GET',headers:h,body:body?JSON.stringify(body):undefined,cache:'no-store'});if(!r.ok)throw Error('Request failed: '+r.status);return r.json()}
async function refresh(){try{const s=await req('/api/status');el('status').textContent=s.stopped?'Workers stopped':'Scheduler enabled (not proof of live workers)';el('agents').replaceChildren();for(const a of s.agents){const tr=document.createElement('tr');const t=s.tasks.filter(t=>t.agent===a.id&&t.state==='running');for(const v of [a.id,a.responsibility,a.branch,a.paused?'Paused':t.length?'Running: '+t[0].id:'No active lease']){const td=document.createElement('td');td.textContent=v;tr.append(td)}el('agents').append(tr)}el('details').textContent=JSON.stringify({tasks:s.tasks,events:s.events,budget_policy:s.budget_policy,reserved_cents:s.reserved_cents,actual_provider_cost_cents:s.actual_provider_cost_cents,pulls:s.pulls,observations:s.observations,github_requests_recorded:s.github_requests_recorded},null,2)}catch(e){el('status').textContent=e.message}}
el('refresh').onclick=refresh;el('apply').onclick=async()=>{try{await req('/api/control',{action:el('action').value,target:el('target').value,value:Number(el('priority').value)});await refresh()}catch(e){el('status').textContent=e.message}};'''


def server(queue,token,port=8765,*,monitor_token=None):
    if not token or len(token)<24 or not token.isascii(): raise ValueError('Use a random ASCII operator token of at least 24 characters')
    if monitor_token is not None and (len(monitor_token)<32 or not monitor_token.isascii() or hmac.compare_digest(token,monitor_token)):
        raise ValueError('Use a separate random ASCII monitor token of at least 32 characters')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass  # do not log headers or user-controlled paths
        def reply(self,status,data,ctype='application/json'):
            body=data.encode() if isinstance(data,str) else json.dumps(data,allow_nan=False).encode()
            self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'");self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def auth(self):
            value=self.headers.get('Authorization','')
            return hmac.compare_digest(value.encode(),('Bearer '+token).encode())
        def do_GET(self):
            if self.path=='/api/monitor-status':
                if monitor_token is None or not hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+monitor_token).encode()):
                    return self.reply(401,{'error':'Unauthorized'})
                try: data=project_status(queue.snapshot())
                except (ValueError,TypeError,KeyError): return self.reply(503,{'error':'Monitor status unavailable'})
                return self.reply(200,data)
            if self.path=='/': return self.reply(200,HTML,'text/html; charset=utf-8')
            if self.path=='/dashboard.js': return self.reply(200,JS,'application/javascript')
            if not self.auth(): return self.reply(401,{'error':'Unauthorized'})
            if self.path=='/api/status': return self.reply(200,queue.snapshot())
            return self.reply(404,{'error':'Not found'})
        def do_POST(self):
            if not self.auth(): return self.reply(401,{'error':'Unauthorized'})
            if self.path!='/api/control': return self.reply(404,{'error':'Not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096 or self.headers.get('Content-Type')!='application/json': raise ValueError('Invalid request')
                self.connection.settimeout(5)
                data=json.loads(self.rfile.read(n))
                queue.control(data['action'],data.get('target'),data.get('value'))
            except (ValueError,TypeError,KeyError,AttributeError,TimeoutError): return self.reply(400,{'error':'Invalid control'})
            return self.reply(200,{'ok':True})
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)
