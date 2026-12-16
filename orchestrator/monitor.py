"""Loopback authenticated JSON monitoring; OS-authenticated CLI handles writes."""
import argparse
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from orchestrator.runtime import Queue


def handler(q,token):
    if len(token)<32: raise ValueError('monitor token must have at least 32 characters')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            if not hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode()):
                self.send_error(401); return
            if self.path!='/status': self.send_error(404); return
            data=json.dumps(q.snapshot()).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    return Handler

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--port',type=int,default=8765); a=p.parse_args()
    ThreadingHTTPServer(('127.0.0.1',a.port),handler(Queue(a.db),os.environ['DYNNAV_MONITOR_TOKEN'])).serve_forever()
