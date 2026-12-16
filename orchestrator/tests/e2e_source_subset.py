import argparse,hashlib,json,shutil,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from orchestrator.runtime import Queue,supervise

remote='a7d1684a48b0b1fd103d24168594adec81c50f96'
expected={
'dynnav/planners/grid_map.py':'f29e849873213cfab3cc358e3f01fad519faa65a',
'dynnav/recoverability_belief.py':'6264508f50bcfe17d55c24312bc051c1b0bf7b1f',
'dynnav/recoverability_joint.py':'7e08c840bfd31c48377ba55885736da179caa629',
'dynnav/recoverability.py':'a901172202d78175199debc88d6a1120900416bd',
'benchmarks/agent10/hazard_candidate.py':'9d4d153f44ca22688cc720f7dd1355a2d861e481',
'benchmarks/agent10/hazard_benchmark.py':'10809e317694b0b5e7951da0cdc8daab8c990639',
'benchmarks/agent10/support_candidate.py':'a9140e1f1171e39331e7ca40be0949582b352236',
'benchmarks/agent10/support_benchmark.py':'69b5084b89ba583d8b8f85904faad8f545361f1c',
'benchmarks/agent10/run.py':'9bb6d91d70b2c5e2982a2f883f2474833113b2df',
'benchmarks/agent10/recoverability_candidate.py':'64dfffed9bcea9e01efc717228290d6e32d21e77'}
def blob(p):
 b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
parser=argparse.ArgumentParser(description='Run the bounded, hash-pinned source-subset experiment')
parser.add_argument('--source-dir',required=True,type=Path)
parser.add_argument('--output',required=True,type=Path)
args=parser.parse_args()
with tempfile.TemporaryDirectory(prefix='dynnav-orchestration-e2e-') as tmp:
 root=Path(tmp); mirror=root/'verified-source-subset';mirror.mkdir()
 for name,sha in expected.items():
  src=args.source_dir/name
  assert blob(src)==sha,(name,blob(src),sha)
  dst=mirror/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
 # Deliberately use empty import shims instead of unverified transitive modules.
 for name in ['dynnav/__init__.py','dynnav/planners/__init__.py']:
  (mirror/name).write_text('')
 subprocess.run(['git','init','-q',str(mirror)],check=True)
 subprocess.run(['git','-C',str(mirror),'add','.'],check=True)
 subprocess.run(['git','-C',str(mirror),'-c','user.name=Local verification fixture','-c','user.email=fixture@example.invalid','commit','-qm','Hash-verified DynNav source subset'],check=True)
 sha=subprocess.check_output(['git','-C',str(mirror),'rev-parse','HEAD'],text=True).strip()
 wrapper=str(Path(__file__).resolve().parents[1]/'workspace_job.py')
 prefix=[sys.executable,wrapper,'--mirror',str(mirror),'--commit',sha,'--',sys.executable,'-c']
 verification='from benchmarks.agent10.hazard_benchmark import PAIRS,verify;from benchmarks.agent10.support_candidate import independent_support,joint_support;n=verify(((PAIRS[0][0],independent_support),(PAIRS[1][0],joint_support)));assert n==1006,n;print(f"differential checks passed: {n}")'
 hashcode='from pathlib import Path;import hashlib;expected='+repr(expected)+';actual={p:hashlib.sha1(f"blob {len(b)}\\0".encode()+b).hexdigest() for p in expected for b in [Path(p).read_bytes()]};assert actual==expected;print(f"source blobs verified: {len(actual)}")'
 review='import ast;from pathlib import Path;paths=list(Path("benchmarks/agent10").glob("*.py"))+[p for p in Path("dynnav").rglob("*.py") if p.name!="__init__.py"];[ast.parse(p.read_text(),filename=str(p)) for p in paths];print(f"source syntax checks passed: {len(paths)}")'
 q=Queue(root/'queue.sqlite3');q.control('start')
 for agent in ('10','07','12'):q.control('resume',agent)
 q.add('performance-differential','10','verify','performance-read',priority=10)
 q.add('source-integrity','07','hashes','integrity-read',priority=10)
 q.add('dependent-source-review','12','review','review-read',priority=20,deps=['performance-differential','source-integrity'])
 catalog={name:{'agent':agent,'argv':prefix+[cmd],'replay_safe':True,'timeout':120} for name,agent,cmd in [('verify','10',verification),('hashes','07',hashcode),('review','12',review)]}
 started=time.monotonic();supervise(q,catalog,root/'workspaces',workers=2,once=True);elapsed=time.monotonic()-started
 snap=Queue(q.path).snapshot();assert all(t['status']=='done' for t in snap['tasks']),snap['tasks']
 tasks=[]
 for task in snap['tasks']:
  result=json.loads(task['result']);log=Path(result['log']).read_text();print(task['id'],log.strip().splitlines()[-1],f"({result['seconds']:.3f}s)")
  tasks.append({'task':task['id'],'role':task['agent'],'state':task['status'],'attempts':task['attempts'],'exit':result['exit'],'elapsed_seconds':round(result['seconds'],6),'checkout_commit':sha,'output':log.replace(str(root),'[temporary fixture]')})
 events=[{k:e[k] for k in ('seq','task','event')} for e in snap['events'][::-1]]
 report={'kind':'local orchestration integration test','remote_source_ref':remote,'local_fixture_commit':sha,'source_blob_hashes':expected,'local_import_shims':['dynnav/__init__.py','dynnav/planners/__init__.py'],'limitations':'10 remote-matching source files plus 2 local empty import shims; not a full remote checkout. Deterministic work packages, not LLM sessions. No network, commits to remote, merges or paid model calls in workers.','worker_limit':2,'elapsed_seconds':round(elapsed,6),'tasks':tasks,'events':events,'reserved_microdollars':snap['reserved_microdollars'],'scheduler_stopped_on_exit':bool(snap['controls'][0]['value'])}
 args.output.write_text(json.dumps(report,indent=2)+'\n')
 print('Orchestration E2E PASS; elapsed',round(elapsed,3),'seconds; reservations',snap['reserved_microdollars'])
