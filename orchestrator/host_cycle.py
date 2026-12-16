"""One bounded scheduled cycle on an authorized DynNav host."""
import argparse
import fcntl
import json
import os
import sqlite3
import subprocess
from pathlib import Path
from runtime import Queue, SHA, AGENTS
from github_gate import GitHub, cycle
from publish import publish


def assign_audits(q,state,repo):
    """Deduplicate safe read-only tasks by agent+revision. Never execute remote text."""
    outcomes=[]
    for agent in state['agents']:
        sha=agent.get('head'); aid=agent['agent']
        if not isinstance(sha,str) or not SHA.fullmatch(sha): continue
        id=f'A{aid:02d}-audit-{sha}'
        if subprocess.run(['git','-C',str(repo),'cat-file','-e',sha+'^{commit}'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10).returncode:
            outcomes.append({'task':id,'status':'source_missing'}); continue
        try:
            q.add(dict(id=id,agent=aid,priority=2,kind='audit',seconds=120,sha=sha,deps=[]))
            outcomes.append({'task':id,'status':'queued'})
        except sqlite3.IntegrityError:
            outcomes.append({'task':id,'status':'already_registered'})
    return outcomes


def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',type=Path,required=True); p.add_argument('--repo',type=Path,required=True); p.add_argument('--workspaces',type=Path,required=True); p.add_argument('--directory',type=Path,required=True); p.add_argument('--policy',type=Path,required=True); p.add_argument('--apply',action='store_true'); p.add_argument('--refresh',action='store_true'); a=p.parse_args()
    remote=subprocess.check_output(['git','-C',str(a.repo),'remote','get-url','origin'],text=True,timeout=10).strip()
    if remote not in ('https://github.com/panagiotagrosdouli/DynNav.git','https://github.com/panagiotagrosdouli/DynNav','git@github.com:panagiotagrosdouli/DynNav.git'): p.error('DynNav origin required')
    policy=json.loads(a.policy.read_text()); q=Queue(a.db); g=GitHub(os.environ.get('DYNNAV_GITHUB_TOKEN'))
    stopped=lambda: bool(q.snapshot()['control'][0]['stopped'])
    a.directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (a.directory/'host.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        refresh={'status':'not_requested'}
        if a.refresh and not stopped():
            refs=['main']+[x['existing_branch'] for x in AGENTS]
            env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL') if k in os.environ}
            env.update(GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
            try:
                r=subprocess.run(['git','-c','core.hooksPath=/dev/null','-C',str(a.repo),'fetch','--no-tags','--no-recurse-submodules','origin',*[f'+refs/heads/{x}:refs/remotes/origin/{x}' for x in refs]],env=env,capture_output=True,timeout=180)
                refresh={'status':'success' if r.returncode==0 else 'failed','exit':r.returncode,'stderr':r.stderr.decode(errors='replace')[-1000:]}
            except subprocess.TimeoutExpired: refresh={'status':'timeout'}
        state=cycle(g,a.directory,policy,a.apply and policy.get('merge_enabled') is True,stopped)
        state['source_refresh']=refresh
        if not stopped(): state['assignments']=assign_audits(q,state,a.repo)
        if a.apply and policy.get('publish_enabled') is True and not stopped():
            snapshot=q.snapshot(); known={r['task'] for r in snapshot['publications']}
            for t in snapshot['tasks']:
                if t['status']=='done' and t['kind']=='codex' and t['id'] not in known:
                    r=json.loads(t['result'])
                    if r.get('commit') and r['commit']!=t['source_sha']:
                        state['publication']=publish(g,q,t['id'],a.workspaces); break
        temp=a.directory/'host.tmp'; temp.write_text(json.dumps(state,indent=2)); temp.replace(a.directory/'host.json')
        print(json.dumps(state,indent=2))

if __name__=='__main__': main()
