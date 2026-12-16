import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer
from orchestrator.monitor import handler
from orchestrator.runtime import Queue

class Tests(unittest.TestCase):
    def test_auth_and_state(self):
        with tempfile.TemporaryDirectory() as d:
            q=Queue(Path(d)/'state.db'); token='x'*32
            s=ThreadingHTTPServer(('127.0.0.1',0),handler(q,token)); t=threading.Thread(target=s.serve_forever); t.start()
            try:
                url='http://127.0.0.1:'+str(s.server_port)+'/status'
                with self.assertRaises(urllib.error.HTTPError) as err: urllib.request.urlopen(url)
                self.assertEqual(err.exception.code,401)
                q.stop(); r=urllib.request.Request(url,headers={'Authorization':'Bearer '+token})
                with urllib.request.urlopen(r) as response: data=json.load(response)
                self.assertTrue(data['stopped']); self.assertEqual(len(data['agents']),12)
            finally: s.shutdown(); t.join(); s.server_close()
