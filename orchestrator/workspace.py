"""Prepare isolated, local Git work packages; never push or start paid models."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from .roles import ROLES

ORIGIN='https://github.com/panagiotagrosdouli/DynNav.git'


def git(repo,*args):
    return subprocess.run(['git','-c','core.hooksPath=/dev/null','-C',str(repo),*args],check=True,capture_output=True,text=True,timeout=60).stdout.strip()


def prepare(repo,state,agent,task,source,objective):
    if agent not in ROLES or not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',task) or not re.fullmatch('[a-f0-9]{40}',source):
        raise ValueError('invalid agent, task or pinned source')
    repo=Path(repo).resolve(); state=Path(state).resolve()
    if git(repo,'remote','get-url','origin')!=ORIGIN:
        raise ValueError('only the authorized DynNav origin is supported')
    if state.is_relative_to(repo) or repo.is_relative_to(state):
        raise ValueError('workspace state must be separate from checkout')
    if git(repo,'rev-parse','--verify',source+'^{commit}')!=source:
        raise ValueError('source is not exact commit')
    branch=f'autonomous/agent-{agent}/{task}'
    workspace=state/'worktrees'/agent/task
    if workspace.exists():
        raise FileExistsError('existing workspace: inspect before retry')
    workspace.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
    git(repo,'worktree','add','-b',branch,str(workspace),source)
    if git(workspace,'rev-parse','HEAD')!=source or git(workspace,'branch','--show-current')!=branch:
        raise RuntimeError('worktree mismatch; preserve for inspection')
    receipt=dict(agent=agent,task=task,branch=branch,source=source,workspace=str(workspace),
                 prompt=ROLES[agent]['system_prompt']+'\nTask: '+objective,
                 acceptance=ROLES[agent]['acceptance'],model_enabled=False,
                 scope='local worktree prepared; no model, commit, push or live agent activity')
    record=state/'worktrees'/agent/(task+'.json')
    with record.open('x') as f: json.dump(receipt,f,indent=2)
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--repo',required=True); p.add_argument('--state',required=True); p.add_argument('--agent',required=True); p.add_argument('--task',required=True); p.add_argument('--source',required=True); p.add_argument('--objective',required=True); a=p.parse_args()
    print(json.dumps(prepare(a.repo,a.state,a.agent,a.task,a.source,a.objective),indent=2))


if __name__=='__main__': main()
