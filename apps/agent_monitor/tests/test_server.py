import base64
import http.client
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from apps.agent_monitor.server import fetch_snapshot, handler, render

PASSWORD='p'*32
TOKEN='t'*32


def fixture():
    return {'schema_version':'dynnav-monitor-v1','observed_at':time.time(),'quarantines':[],'agents':[{'id':f'{i:02}','role':f'role {i}','branch':f'branch-{i}','paused':0} for i in range(1,13)],'tasks':[{'id':'<script>','agent':'05','kind':'simulation_audit','status':'done','attempts':1,'heartbeat':1000,'reported_mission_passed':False,'result':'do-not-show'}],'events':[{'seq':1,'ts':1000,'task':'<script>','event':'done'}],'stopped':False,'actual_provider_cost_cents':None}


class Monitor(unittest.TestCase):
    def start(self,cls):
        server=ThreadingHTTPServer(('127.0.0.1',0),cls)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        return server.server_port

    def request(self,port,method='GET',path='/',auth=True,host=None):
        headers={}
        if auth: headers['Authorization']='Basic '+base64.b64encode(('operator:'+PASSWORD).encode()).decode()
        if host: headers['Host']=host
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
        try:
            conn.request(method,path,headers=headers); r=conn.getresponse(); return r.status,dict(r.getheaders()),r.read().decode()
        finally: conn.close()

    def test_render_uses_actual_state_and_escapes(self):
        page=render(fixture()); self.assertIn('branch-5',page); self.assertIn('done',page); self.assertIn('&lt;script&gt;',page)
        self.assertNotIn('<script>',page); self.assertNotIn('do-not-show',page); self.assertIn('Archived mission FAIL',page); self.assertIn('API usage/cost not reported',page)

    def test_invalid_schema_rejected(self):
        s=fixture(); s['tasks'][0]['status']='invented'
        with self.assertRaises(ValueError): render(s)
        s=fixture(); s['agents'].pop()
        with self.assertRaises(ValueError): render(s)

    def test_version_freshness_blocked_and_quarantine(self):
        for version in ('legacy', None):
            s=fixture(); s['schema_version']=version
            with self.assertRaises(ValueError): render(s)
        s=fixture(); s['observed_at']-=120
        with self.assertRaises(ValueError): render(s)
        s=fixture(); s['tasks'][0].update(status='blocked',reported_mission_passed=None)
        s['quarantines']=[{'task':'<script>','agent':'05','at':1000}]
        page=render(s)
        self.assertIn('blocked',page); self.assertIn('quarantined',page)
        self.assertNotIn('Archived mission PASS',page)

    def test_authenticated_loopback_dashboard(self):
        port=self.start(handler(fixture,PASSWORD)); status,headers,body=self.request(port)
        self.assertEqual(status,200); self.assertEqual(headers['Cache-Control'],'no-store'); self.assertIn("frame-ancestors 'none'",headers['Content-Security-Policy']); self.assertIn('role 12',body)
        self.assertNotIn(PASSWORD,body); self.assertEqual(self.request(port,auth=False)[0],401)
        self.assertEqual(self.request(port,host='evil.example')[0],403); self.assertEqual(self.request(port,'POST')[0],405); self.assertEqual(self.request(port,path='/other')[0],404)

    def test_unavailable_runtime_is_not_idle(self):
        def fail(): raise OSError('secret upstream error')
        port=self.start(handler(fail,PASSWORD)); status,_,body=self.request(port)
        self.assertEqual(status,503); self.assertNotIn('secret',body); self.assertIn('No live state inferred',body)

    def test_real_http_upstream_and_no_redirect(self):
        upstream_snapshot=fixture()
        class Upstream(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                if self.headers.get('Authorization')!='Bearer '+TOKEN: self.send_error(401); return
                if self.path!='/api/monitor-status': self.send_error(404); return
                body=json.dumps(upstream_snapshot).encode(); self.send_response(200); self.end_headers(); self.wfile.write(body)
        port=self.start(Upstream); self.assertEqual(fetch_snapshot(port,TOKEN),upstream_snapshot)
        dash=self.start(handler(lambda:fetch_snapshot(port,TOKEN),PASSWORD)); self.assertEqual(self.request(dash)[0],200)
        class Redirect(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self): self.send_response(302); self.send_header('Location',f'http://127.0.0.1:{port}/api/monitor-status'); self.end_headers()
        redirect=self.start(Redirect)
        with self.assertRaises(OSError): fetch_snapshot(redirect,TOKEN)


if __name__=='__main__': unittest.main()
