"""Local authenticated status/control API; never expose raw tokens or logs."""
import argparse
import hmac
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orchestrator.runtime import Queue


def handler(q, secret):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, status, value):
            data = json.dumps(value, ensure_ascii=True).encode()
            self.send_response(status)
            self.send_header('Content-Type','application/json')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def authorized(self):
            if not hmac.compare_digest(self.headers.get('Authorization','').encode(), ('Bearer '+secret).encode()):
                self.reply(401,{'error':'unauthorized'})
                return False
            return True

        def do_GET(self):
            if self.path == '/':
                data = Path(__file__).with_name('dashboard.html').read_bytes()
                self.send_response(200)
                self.send_header('Content-Type','text/html; charset=utf-8')
                self.send_header('Cache-Control','no-store')
                self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if not self.authorized():
                return
            if self.path!='/status':
                self.reply(404,{'error':'not found'})
                return
            data=q.snapshot()
            roles = json.loads(Path(__file__).with_name('roles.json').read_text())['agents']
            data['roles'] = [{k: r[k] for k in ('id','role','branch')} for r in roles]
            for task in data['tasks']:
                result = json.loads(task['result']) if task['result'] else {}
                task['outcome'] = {k:result[k] for k in ('exit','seconds','reason','error') if k in result}
                for key in ('token','checkpoint','result'):
                    task.pop(key,None)
            for event in data['events']:
                event.pop('detail',None)
            self.reply(200,data)

        def do_POST(self):
            if not self.authorized():
                return
            if self.path!='/control':
                self.reply(404,{'error':'not found'})
                return
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096 or self.headers.get('Content-Type')!='application/json':
                    raise ValueError('bad request')
                body=json.loads(self.rfile.read(n))
                if body['action'] not in ('start','stop','pause','resume','retry','priority'):
                    raise ValueError('unsupported remote control')
                q.control(body['action'],body.get('target',''),body.get('priority'))
                self.reply(200,{'ok':True})
            except (ValueError,TypeError,KeyError):
                self.reply(400,{'error':'invalid control'})
    return Handler


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--db',default='state/queue.sqlite3')
    p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    token=os.environ.get('DYNNAV_MONITOR_TOKEN','')
    if len(token)<32:
        p.error('set DYNNAV_MONITOR_TOKEN to a random secret of at least 32 characters')
    with ThreadingHTTPServer(('127.0.0.1',a.port),handler(Queue(a.db),token)) as server:
        server.serve_forever()


if __name__=='__main__':
    main()
