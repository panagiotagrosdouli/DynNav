"""Bounded deterministic DynNav evidence audit using the real scheduler."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from runtime import Queue, supervise

BLOB='02b3057dbe36024d7ec26cf87355a4bb07b7575a'
RECEIPT='evidence/c03_verified_live_repeat_2026-12-16.json'
ARITHMETIC="""import json, subprocess
from pathlib import Path
p=Path('evidence/c03_verified_live_repeat_2026-12-16.json')
d=json.loads(p.read_text())
assert subprocess.check_output(['git','hash-object',str(p)],text=True).strip()=='02b3057dbe36024d7ec26cf87355a4bb07b7575a'
assert d['status']==4 and d['error_code']==0
assert d['final_error_m']<=d['final_error_limit_m']==.15
assert d['odom_displacement_m']>=d['min_odom_displacement_m']==.3
assert d['final_cell_center_clearance_m']>=d['required_cell_center_clearance_m']
assert d['physical_robot_trials']==0 and d['native_and_controller_points_identical']
print(json.dumps({'scope':'retained receipt arithmetic/identity only, no archive or new ROS run','run':d['run_id'],'job':d['job_id'],'artifact':d['artifact_id'],'goal_margin_m':d['final_error_limit_m']-d['final_error_m'],'odom_margin_m':d['odom_displacement_m']-d['min_odom_displacement_m'],'clearance_margin_m':d['final_cell_center_clearance_m']-d['required_cell_center_clearance_m'],'physical_robot_trials':0},indent=2))
"""
SCOPE="""import json
from pathlib import Path
d=json.loads(Path('evidence/c03_verified_live_repeat_2026-12-16.json').read_text())
assert d['native_length_m']==d['controller_length_m']
assert 'no causal evidence' in d['scope'] and 'Prior failures remain' in d['scope']
assert d['physical_robot_trials']==0
print('PASS: identical route lengths, no causal improvement inference, no physical evidence, prior failures retained.')
"""


def run(receipt,root):
    root=root.resolve(); root.mkdir(mode=0o700,parents=True,exist_ok=False)
    payload=receipt.read_bytes()
    if hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload).hexdigest()!=BLOB: raise ValueError('expected exact retained C03 receipt')
    repo=root/'source'; (repo/'evidence').mkdir(parents=True)
    (repo/RECEIPT).write_bytes(payload); (repo/'audit_receipt.py').write_text(ARITHMETIC); (repo/'audit_scope.py').write_text(SCOPE)
    def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],text=True,timeout=20).strip()
    git('init','-q'); git('add','.'); git('-c','user.name=DynNav test harness','-c','user.email=fixture@example.invalid','commit','-qm','Exact retained receipt and local audit scripts'); sha=git('rev-parse','HEAD')
    q=Queue(root/'state.db')
    for i,agent,script in [(1,6,'audit_receipt.py'),(2,7,'audit_scope.py')]: q.add(dict(id=f'C03-review-{i}',agent=agent,priority=1,sha=sha,seconds=15,kind='test',commands=[[sys.executable,script]],deps=[]))
    q.add(dict(id='C03-integration-inventory',agent=12,priority=1,sha=sha,seconds=15,kind='audit',deps=['C03-review-1','C03-review-2']))
    supervise(q,repo,root/'work',workers=2,once=True)
    state=q.snapshot(); rows=[]
    for t in state['tasks']:
        result=json.loads(t['result']); log=(Path(result['workspace']).parent/'run.log').read_bytes()
        rows.append({'id':t['id'],'agent':t['agent'],'status':t['status'],'attempts':t['attempts'],'exit':result['exit'],'branch':result['branch'],'log_sha256':hashlib.sha256(log).hexdigest(),'stdout':log.decode(errors='replace')})
    report={'scope':'deterministic selected-file Git fixture, not a full DynNav checkout or AI/model execution','receipt_blob':BLOB,'fixture_commit':sha,'tasks':rows,'usage':state['usage'],'source_unchanged':git('rev-parse','HEAD')==sha,'paid_api_requests':0}
    (root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not all(x['status']=='done' for x in rows) or not report['source_unchanged']: raise RuntimeError('bounded run failed; retained report')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--receipt',type=Path,required=True); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); print(json.dumps(run(a.receipt,a.output),indent=2))
