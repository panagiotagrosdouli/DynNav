"""Opt-in local-model Codex adapter. No paid provider or network credentials.

Run only on an operator-controlled, egress-restricted host with a local Ollama
model and a verified Codex installation. No model is downloaded by this code.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def changed_paths(run):
    tracked=run(['git','diff','--name-only','--no-renames','-z','HEAD'])
    untracked=run(['git','ls-files','--others','--exclude-standard','-z'])
    return sorted(set(p for raw in (tracked,untracked) for p in raw.decode('utf-8').split('\0') if p))


def check_scope(paths, allowed):
    for path in paths:
        if (path.startswith(('.git/','.github/','orchestrator/')) or path in ('.git','.gitmodules') or
                any(p in ('.env','.git') for p in Path(path).parts) or
                not any(path==a or path.startswith(a+'/') for a in allowed)):
            raise ValueError('change outside allowed coding scope')
        if Path(path).is_symlink():
            raise ValueError('symlink change requires manual review')


def build(spec, prompt, model, verification, role_prompt):
    if not re.fullmatch(r'[A-Za-z0-9._:/-]{1,120}',model) or 'cloud' in model.lower():
        raise ValueError('explicit non-cloud local model required')
    if not verification or not isinstance(verification,list) or not all(isinstance(a,str) and a for a in verification):
        raise ValueError('independent verification command required')
    if '.' in spec['paths']:
        raise ValueError('coding tasks require narrow paths')
    if spec['agent']==12:
        raise ValueError('coordinator merge authority is not a coding worker')
    payload={'prompt':role_prompt+'\nAssigned task: '+prompt+'\nAllowed paths: '+json.dumps(spec['paths']),
             'paths':spec['paths'],'model':model,'verification':verification,'sha':spec['sha']}
    return dict(spec,argv=[sys.executable,str(Path(__file__).resolve()),json.dumps(payload)])


def execute(payload):
    def run(argv): return subprocess.check_output(argv)
    def git(*args): return run(['git','-c','core.hooksPath=/dev/null',*args]).decode().strip()
    branch=git('symbolic-ref','--short','HEAD')
    if git('rev-parse','HEAD')!=payload['sha'] or not branch.startswith('ultimate/runtime/'):
        raise ValueError('incorrect isolated starting revision')
    if any(os.environ.get(k) for k in ('OPENAI_API_KEY','CODEX_API_KEY','GITHUB_TOKEN','GH_TOKEN')):
        raise ValueError('worker must not inherit credentials')
    subprocess.run(['codex','exec','--oss','--local-provider','ollama','--model',payload['model'],
                    '--sandbox','workspace-write','--ask-for-approval','never','--ignore-user-config','--json',
                    payload['prompt']],check=True,stdin=subprocess.DEVNULL)
    if git('rev-parse','HEAD')!=payload['sha'] or git('symbolic-ref','--short','HEAD')!=branch:
        raise ValueError('agent must not commit or change branch')
    check_scope(changed_paths(run),payload['paths'])
    subprocess.run(payload['verification'],check=True,stdin=subprocess.DEVNULL)
    if git('rev-parse','HEAD')!=payload['sha'] or git('symbolic-ref','--short','HEAD')!=branch:
        raise ValueError('verification changed Git head')
    paths=changed_paths(run)
    check_scope(paths,payload['paths'])
    if paths:
        git('add','-A','--',*paths)
        git('diff','--cached','--check')
        git('-c','user.name=DynNav Runtime','-c','user.email=runtime@example.invalid','commit','-m','Validated local coding attempt')
    print(json.dumps({'local_commit':git('rev-parse','HEAD'),'changed_paths':paths,'verification_exit':0}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('payload'); execute(json.loads(p.parse_args().payload))
