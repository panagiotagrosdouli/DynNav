"""Coordinator-only, receipt-gated publication of one tested local candidate."""
import argparse
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.error
import urllib.parse

from .github import GitHub, REPO
from .runtime import load_config
from .store import Store, safe_path


def local_git(repo,*args):
    env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':'/nonexistent',
         'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0'}
    return subprocess.check_output(['git','--literal-pathspecs','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false','-C',str(repo),*args],env=env,timeout=30,stderr=subprocess.DEVNULL)


def get_ref(api,branch):
    try: return api.request('/git/ref/heads/'+branch)['object']['sha']
    except urllib.error.HTTPError as e:
        if e.code==404: return None
        raise


def publish(api,task,receipt,policy,workspace_root,role_branch):
    """No force-push, no merge, no publication of a reconstructed/synthetic commit."""
    if policy.get('enable_publish') is not True: raise RuntimeError('publication disabled')
    if sum(api.congestion().values())>policy['max_active_ci']: raise RuntimeError('CI capacity gate')
    s,r,cp=task['spec'],task['result'],task['checkpoint']
    source,candidate,branch=s['sha'],r['commit'],r['branch']
    if s['kind']!='codex-local' or r.get('tests_passed') is not True or source==candidate:
        raise ValueError('no tested code-change candidate')
    if not all(isinstance(v,str) and re.fullmatch(r'[0-9a-f]{40}',v) for v in (source,candidate)):
        raise ValueError('invalid revision')
    if not re.fullmatch(r'ultimate/runtime/agent-'+re.escape(s['agent'])+'/'+re.escape(s['id'])+r'-[0-9a-f]{12}',branch):
        raise ValueError('candidate branch outside assigned namespace')
    repo=Path(cp['workspace']).resolve(); root=Path(workspace_root).resolve()
    if not repo.is_relative_to(root) or not repo.is_dir(): raise ValueError('unapproved workspace')
    if (local_git(repo,'rev-parse','HEAD').decode().strip()!=candidate
            or local_git(repo,'symbolic-ref','--short','HEAD').decode().strip()!=branch
            or local_git(repo,'status','--porcelain','--untracked-files=no')):
        raise ValueError('candidate changed after tests')
    if local_git(repo,'show','-s','--format=%P',candidate).decode().strip()!=source:
        raise ValueError('candidate must be one commit directly on pinned source')
    diff=local_git(repo,'diff','--no-ext-diff','--no-textconv','--binary','--full-index',source,candidate)
    if not diff or len(diff)>8_000_000: raise ValueError('empty or oversized diff')
    digest=hashlib.sha256(diff).hexdigest(); base=receipt.get('base_ref')
    if (receipt.get('task')!=s['id'] or receipt.get('source')!=source or receipt.get('candidate')!=candidate
            or receipt.get('diff_sha256')!=digest or receipt.get('approved') is not True
            or receipt.get('reviewer') not in policy['trusted_reviewers'] or base not in ('main',role_branch)):
        raise ValueError('exact reviewed publication receipt required')
    if get_ref(api,base)!=source: raise RuntimeError('remote base moved or source not present')
    remote=api.request('/git/commits/'+source)
    base_tree=local_git(repo,'show','-s','--format=%T',source).decode().strip()
    final_tree=local_git(repo,'show','-s','--format=%T',candidate).decode().strip()
    if remote['tree']['sha']!=base_tree: raise RuntimeError('local source tree does not match GitHub')
    existing=get_ref(api,branch)
    if existing is None:
        raw=local_git(repo,'diff','--name-status','-z','--no-renames',source,candidate).decode().split('\0')
        if raw[-1]!='' or len(raw[:-1])%2: raise ValueError('invalid diff paths')
        entries=[]; payloads={}; total=0
        for status,path in zip(raw[0:-1:2],raw[1:-1:2]):
            if status not in ('A','M','D') or not safe_path(path) or not any(path==p or path.startswith(p+'/') for p in s['paths']):
                raise ValueError('out-of-scope or unsupported change')
            mode,typ,blob=local_git(repo,'ls-tree','-z',source if status=='D' else candidate,'--',path).decode().split('\t',1)[0].split()
            if typ!='blob' or mode not in ('100644','100755'): raise ValueError('special file requires manual review')
            if status=='D': entries.append({'path':path,'mode':mode,'type':'blob','sha':None}); continue
            size=int(local_git(repo,'cat-file','-s',blob)); total+=size
            if size>2_000_000 or total>8_000_000: raise ValueError('publication size limit')
            content=local_git(repo,'cat-file','blob',blob)
            if hashlib.sha1(f'blob {len(content)}\0'.encode()+content).hexdigest()!=blob: raise ValueError('local blob mismatch')
            payloads[blob]=content
            entries.append({'path':path,'mode':mode,'type':'blob','sha':blob})
        for blob,content in payloads.items():
            remote_blob=api.request('/git/blobs','POST',{'content':base64.b64encode(content).decode(),'encoding':'base64'})['sha']
            if remote_blob!=blob: raise RuntimeError('remote blob mismatch')
        tree=api.request('/git/trees','POST',{'base_tree':base_tree,'tree':entries})['sha']
        if tree!=final_tree: raise RuntimeError('remote candidate tree mismatch')
        remote_sha=api.request('/git/commits','POST',{'message':'Reviewed DynNav task '+s['id'],'tree':tree,'parents':[source]})['sha']
        api.request('/git/refs','POST',{'ref':'refs/heads/'+branch,'sha':remote_sha})
    else:
        remote_sha=existing
    check=api.request('/git/commits/'+remote_sha)
    if check['tree']['sha']!=final_tree or [p['sha'] for p in check['parents']]!=[source] or get_ref(api,branch)!=remote_sha:
        raise RuntimeError('existing remote branch does not match reviewed candidate')
    query=urllib.parse.urlencode({'state':'all','head':REPO.split('/')[0]+':'+branch,'base':base})
    matches=api.pages('/pulls?'+query)
    if len(matches)>1: raise RuntimeError('ambiguous PR history')
    if matches:
        p=matches[0]
        if p['head']['sha']!=remote_sha: raise RuntimeError('existing PR head mismatch')
    else:
        if get_ref(api,base)!=source: raise RuntimeError('remote base moved before PR creation')
        p=api.request('/pulls','POST',{'title':'DynNav Agent '+s['agent']+': '+s['id'],'head':branch,'base':base,'draft':True,
            'body':'Reviewed local candidate tree '+final_tree+'; pinned source '+source+'; local tests passed. Scientific acceptance and remote CI pending. No self-merge.'})
    return {'pr':p['number'],'url':p['html_url'],'local_commit':candidate,'remote_commit':remote_sha,'tree':final_tree,'branch':branch,'base':base,'diff_sha256':digest}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--db',required=True); p.add_argument('--config',required=True)
    p.add_argument('--policy',required=True); p.add_argument('--receipt',required=True); p.add_argument('--workspace-root',required=True); p.add_argument('--task',required=True)
    a=p.parse_args(); cfg=load_config(a.config); store=Store(a.db,cfg)
    with open(a.db+'.publish.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        task=store.publication_task(a.task)
        result=publish(GitHub(os.environ.get('DYNNAV_COORDINATOR_TOKEN')),task,json.loads(Path(a.receipt).read_text()),
                       json.loads(Path(a.policy).read_text()),a.workspace_root,cfg['agents'][task['spec']['agent']]['branch'])
        store.record_publication(a.task,result); print(json.dumps(result,indent=2))


if __name__=='__main__': main()
