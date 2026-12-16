"""Exercise real independent OS processes against one local SQLite database."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from orchestrator.runtime import Queue

CLAIM = '''import json,sys
from orchestrator.runtime import Queue
q=Queue(sys.argv[1]); print(json.dumps(q.claim(lease=10,max_workers=4)),flush=True)
'''
CRASH = '''import os,sys
from orchestrator.runtime import Queue
q=Queue(sys.argv[1]); q.claim(lease=0.1); os._exit(7)
'''

class ProcessTests(unittest.TestCase):
    def test_independent_process_claims(self):
        with tempfile.TemporaryDirectory() as d:
            q=Queue(Path(d)/'state.db')
            for i in range(8): q.submit(str(i),'09','sha256',{'text':'x'},scope='scope-'+str(i))
            ps=[subprocess.Popen([sys.executable,'-c',CLAIM,q.path],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(8)]
            try:
                rows=[]
                for p in ps:
                    out,err=p.communicate(timeout=10); self.assertEqual(p.returncode,0,err); rows.append(json.loads(out))
                self.assertEqual(sum(r is not None for r in rows),1)
            finally:
                for p in ps:
                    if p.poll() is None: p.kill(); p.communicate()
    def test_process_crash_and_operator_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            q=Queue(Path(d)/'state.db'); q.submit('crash','09','sha256',{'text':'x'})
            p=subprocess.run([sys.executable,'-c',CRASH,q.path],timeout=10); self.assertEqual(p.returncode,7)
            time.sleep(.2)
            self.assertIsNone(q.claim()); self.assertEqual(q.snapshot()['tasks'][0]['status'],'quarantined')
            q.recover('crash',confirmed_dead=True); a=q.claim(); self.assertEqual(a['attempts'],2)
            self.assertTrue(q.finish('crash',a['token'],True,{'recovered':True}))
            self.assertEqual(q.snapshot()['tasks'][0]['status'],'done')
