import asyncio
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from orchestrator.core import Queue
from orchestrator.scheduler import execute,run


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.db=self.root/'q.db'; self.q=Queue(self.db)

    def add(self,id,agent='01',resource='same'):
        self.q.add(id,agent,'audit',{'paths':['missing.py']},resource,max_attempts=1)

    def test_multi_process_claim(self):
        for i in range(4): self.add(str(i),f'{i+1:02}')
        code="import sys,json; from orchestrator.core import Queue; print(json.dumps(Queue(sys.argv[1]).claim(workers=4)))"
        procs=[subprocess.Popen([sys.executable,'-c',code,str(self.db)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(4)]
        claimed=[]
        for p in procs:
            out,err=p.communicate(timeout=10); self.assertEqual(p.returncode,0,err); claimed.append(json.loads(out))
        self.assertEqual(sum(r is not None for r in claimed),1)

    def test_crash_reopen_and_quarantine(self):
        self.q.add('recover','01','audit',{'paths':['missing.py']},'same',max_attempts=2)
        code="import sys,os; from orchestrator.core import Queue; assert Queue(sys.argv[1]).claim(lease=1); os._exit(0)"
        subprocess.run([sys.executable,'-c',code,str(self.db)],check=True,timeout=10)
        reopened=Queue(self.db)
        self.assertIsNone(reopened.claim(now=time.time()+2))
        self.assertEqual(reopened.snapshot()['tasks'][0]['status'],'quarantined')
        self.assertTrue(reopened.recover('recover',worker_confirmed_stopped=True))
        self.assertEqual(reopened.claim()['attempts'],2)

    def test_actual_worker_failure_and_restart(self):
        self.add('bad'); asyncio.run(run(self.q,self.root,self.root/'attempts',once=True))
        row=self.q.snapshot()['tasks'][0]; self.assertEqual(row['status'],'failed'); self.assertEqual(json.loads(row['result'])['exit'],1)
        self.q.control('restart',task='bad'); self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'queued')

    def test_preparation_failure_isolated_from_healthy_worker(self):
        (self.root/'valid.py').write_text('x=1\n')
        self.add('bad','01','bad-resource')
        self.q.add('good','04','audit',{'paths':['valid.py']},'good-resource')
        bad=self.q.claim(); good=self.q.claim()
        (self.root/'attempts'/bad['token']).mkdir(parents=True)
        async def scenario():
            await asyncio.gather(*(execute(self.q,job,self.root,self.root/'attempts') for job in (bad,good)))
        asyncio.run(scenario())
        rows={r['id']:r for r in self.q.snapshot()['tasks']}
        self.assertEqual(rows['bad']['status'],'failed')
        self.assertEqual(json.loads(rows['bad']['result']),{'error':'FileExistsError','stage':'prepare'})
        self.assertEqual(rows['good']['status'],'done')
        self.assertEqual(json.loads(rows['good']['result'])['files'][0]['path'],'valid.py')

    def test_spawn_failure_quarantines_and_fences_resource(self):
        self.add('bad','01','shared')
        self.add('next','04','shared')
        job=self.q.claim()
        with patch('orchestrator.scheduler.asyncio.create_subprocess_exec',side_effect=OSError('spawn failed')):
            asyncio.run(execute(self.q,job,self.root,self.root/'attempts'))
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'quarantined')
        self.assertIsNone(self.q.claim())
        self.assertFalse(self.q.finish(job['id'],job['token'],True,{}))
        self.assertFalse(self.q.quarantine(job['id'],'wrong-token','stale'))
        self.assertTrue(self.q.recover('bad',worker_confirmed_stopped=True))
        self.assertEqual(self.q.claim()['id'],'next')

    def test_emergency_stop_terminates_process(self):
        self.add('slow'); job=self.q.claim(); original=asyncio.create_subprocess_exec
        async def scenario():
            launched=asyncio.Event(); children=[]
            async def spawn(*args,**kwargs):
                child=await original(sys.executable,'-c','import time; time.sleep(60)',**kwargs); children.append(child); launched.set(); return child
            with patch('orchestrator.scheduler.asyncio.create_subprocess_exec',side_effect=spawn):
                task=asyncio.create_task(execute(self.q,job,self.root,self.root/'attempts'))
                await asyncio.wait_for(launched.wait(),timeout=5); self.q.control('stop')
                await asyncio.wait_for(task,timeout=5)
            self.assertIsNotNone(children[0].returncode); self.assertNotEqual(children[0].returncode,0)
        asyncio.run(scenario())
        self.assertTrue(self.q.snapshot()['stopped']); self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'failed')


if __name__=='__main__': unittest.main()
