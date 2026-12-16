"""Loopback operational dashboard. No public admin routes or browser-stored token."""
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path


HTML = Path(__file__).with_name('dashboard.html').read_bytes()


def server(store,port,token):
    if not isinstance(token,str) or len(token)<32: raise ValueError('set a random DYNNAV_DASHBOARD_TOKEN (32+ characters)')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass  # do not log auth headers or untrusted payloads
        def reply(self,status,body,kind='application/json'):
            self.send_response(status); self.send_header('Content-Type',kind)
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
        def auth(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'):
                self.reply(403,b'{"error":"host"}'); return False
            auth=self.headers.get('Authorization','')
            if not hmac.compare_digest(auth.encode(),('Bearer '+token).encode()):
                self.reply(401,b'{"error":"unauthorized"}'); return False
            return True
        def do_GET(self):
            if self.path=='/': self.reply(200,HTML,'text/html; charset=utf-8'); return
            if not self.auth(): return
            if self.path=='/status': self.reply(200,json.dumps(store.status()).encode())
            else: self.reply(404,b'{}')
        def do_POST(self):
            if not self.auth(): return
            if self.path!='/control': self.reply(404,b'{}'); return
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 1<=n<=4096: raise ValueError('invalid length')
                self.connection.settimeout(3)
                data=json.loads(self.rfile.read(n))
                if data['action'] not in ('pause','resume','stop','resume-all','priority','retry'):
                    raise ValueError('recovery requires local operator verification')
                store.control(data['action'],data.get('target'),data.get('value'))
            except (ValueError,TypeError,KeyError,TimeoutError): self.reply(400,b'{"error":"invalid control"}'); return
            self.reply(200,b'{"ok":true}')
    http=ThreadingHTTPServer(('127.0.0.1',port),Handler); http.daemon_threads=True
    return http


def serve(store,port):
    with server(store,port,os.environ.get('DYNNAV_DASHBOARD_TOKEN')) as http:
        http.serve_forever()
