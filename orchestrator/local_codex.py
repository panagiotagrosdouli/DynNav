"""Optional local-model candidate worker. No paid API, no remote push or merge."""
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path
from orchestrator.agent_config import configuration


def run_candidate(repo, workspace_root, agent, task_id, commit, model, instruction, prefixes, tick=lambda: True, timeout=600):
    if os.environ.get('DYNNAV_LOCAL_CODEX_ENABLED')!='yes' or os.environ.get('DYNNAV_LOCAL_CODEX_OFFLINE_CONFIRMED')!='yes': raise ValueError('local model execution not enabled')
    config=configuration()[agent]
    if not re.fullmatch('[a-zA-Z0-9_-]{1,100}',task_id) or not re.fullmatch('[a-f0-9]{40}',commit) or not re.fullmatch('[a-zA-Z0-9_.:-]{1,100}',model): raise ValueError('invalid task, pin or local model')
    if 'cloud' in model.lower(): raise ValueError('cloud-backed models prohibited')
    if not prefixes or any(not p or Path(p).is_absolute() or '..' in Path(p).parts or p.startswith(('.git','orchestrator/')) for p in prefixes): raise ValueError('invalid allowed paths')
    if len(instruction)>12000 or not 1<=timeout<=config['timeout_seconds']: raise ValueError('invalid time or prompt budget')
    codex=shutil.which('codex')
    if not codex: raise RuntimeError('Codex CLI missing')
    repo=Path(repo).resolve(); base=Path(workspace_root).resolve()
    if base.is_relative_to(repo) or repo.is_relative_to(base): raise ValueError('workspace root must be separate from source checkout')
    git_env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'LANG':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_LFS_SKIP_SMUDGE':'1'}
    def git(cwd,*args):
        if not tick(): raise RuntimeError('lease lost')
        return subprocess.check_output(['git','-C',str(cwd),*args],stderr=subprocess.STDOUT,timeout=60,env=git_env)
    if git(repo,'remote','get-url','origin').decode().strip() not in ('https://github.com/panagiotagrosdouli/DynNav.git','https://github.com/panagiotagrosdouli/DynNav'): raise ValueError('source is not the authorized repository')
    if git(repo,'rev-parse',commit+'^{commit}').decode().strip()!=commit: raise ValueError('pinned source unavailable')
    parent=base/('agent-'+agent)/task_id
    parent.mkdir(parents=True,mode=0o700,exist_ok=False)
    work=parent/'checkout'; home=parent/'home'; home.mkdir(mode=0o700)
    if not tick(): raise RuntimeError('lease lost')
    subprocess.run(['git','clone','--no-hardlinks','--no-checkout','--',str(repo),str(work)],check=True,timeout=120,capture_output=True,env=git_env)
    git(work,'remote','remove','origin'); git(work,'checkout','--detach',commit)
    branch=config['branch_prefix']+task_id; git(work,'switch','-c',branch)
    # Dedicated home and local-model provider only; do not inherit API or GitHub credentials.
    env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(home),'CODEX_HOME':str(home/'.codex'),'LANG':'C.UTF-8','OLLAMA_HOST':'http://127.0.0.1:11434'}
    prompt=config['system_prompt']+'\nOnly edit '+json.dumps(prefixes)+'. Do not push, merge, or make network requests. Execute appropriate tests and report actual outcomes. Task: '+instruction
    args=[codex,'--oss','--local-provider','ollama','-m',model,'-a','never','exec','--ignore-user-config','--sandbox','workspace-write','--json','-c','sandbox_workspace_write.network_access=false',prompt]
    output=parent/'events.jsonl'; errors=parent/'stderr.log'; start=time.monotonic()
    with output.open('wb') as out, errors.open('wb') as err:
        proc=subprocess.Popen(args,cwd=work,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        try:
            while proc.poll() is None:
                if not tick() or time.monotonic()-start>timeout or output.stat().st_size+errors.stat().st_size>8*1024*1024: raise RuntimeError('lease, time or log budget exceeded')
                time.sleep(.2)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGKILL); proc.wait()
        if proc.returncode: raise RuntimeError('local Codex returned '+str(proc.returncode))
    if output.stat().st_size+errors.stat().st_size>8*1024*1024: raise RuntimeError('log budget exceeded')
    if not tick(): raise RuntimeError('lease lost before checkpoint')
    if git(work,'rev-parse','HEAD').decode().strip()!=commit or git(work,'branch','--show-current').decode().strip()!=branch: raise RuntimeError('agent changed branch or commit; quarantine')
    git(work,'add','-A'); paths=[p.decode('utf-8') for p in git(work,'diff','--cached','--name-only','--no-renames','-z').split(b'\0') if p]
    if not paths or any(not any(p==prefix.rstrip('/') or p.startswith(prefix.rstrip('/')+'/') for prefix in prefixes) for p in paths): raise RuntimeError('empty or out-of-scope change; quarantine')
    patch=git(work,'diff','--cached','--binary')
    if len(patch)>8*1024*1024: raise RuntimeError('patch budget exceeded')
    (parent/'candidate.patch').write_bytes(patch)
    # Candidate only: never infer tests passed from model prose and never publish automatically.
    return {'agent':agent,'branch':branch,'base':commit,'paths':paths,'patch_sha256':hashlib.sha256(patch).hexdigest(),'workspace':str(work),'status':'candidate_requires_independent_review','api_cost_microusd':0,'model':'local Ollama '+model}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('repo'); p.add_argument('workspace_root'); p.add_argument('agent'); p.add_argument('task_id'); p.add_argument('commit'); p.add_argument('model'); p.add_argument('instruction'); p.add_argument('prefixes',nargs='+')
    a=p.parse_args(); print(json.dumps(run_candidate(a.repo,a.workspace_root,a.agent,a.task_id,a.commit,a.model,a.instruction,a.prefixes),indent=2))
