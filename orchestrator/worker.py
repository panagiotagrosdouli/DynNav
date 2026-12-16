"""Trusted, bounded handlers. No arbitrary shell, model calls, writes or merges."""
import ast
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

REPO = 'panagiotagrosdouli/DynNav'


def audit(root, payload):
    root = Path(root).resolve()
    paths = payload['paths']
    if not isinstance(paths,list) or not 1<=len(paths)<=50:
        raise ValueError('1-50 paths required')
    result=[]
    for name in paths:
        p=(root/name).resolve()
        if not p.is_relative_to(root) or not p.is_file() or p.stat().st_size>1_000_000:
            raise ValueError('unsafe or oversized path')
        data=p.read_bytes()
        if p.suffix=='.py':
            ast.parse(data, filename=name)
        result.append(dict(path=name,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),python_syntax=p.suffix=='.py'))
    return dict(scope='read-only file hash and Python syntax audit',files=result)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('redirect rejected')


def github_get(path):
    if not path.startswith('/') or '://' in path:
        raise ValueError('invalid API path')
    headers={'Accept':'application/vnd.github+json','User-Agent':'dynnav-orchestrator'}
    token=os.environ.get('DYNNAV_GITHUB_READ_TOKEN')
    if token:
        headers['Authorization']='Bearer '+token
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+path,headers=headers)
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as response:
        data=response.read(5_000_001)
        if len(data)>5_000_000:
            raise ValueError('API response too large')
        return json.loads(data)


def monitor(get=github_get):
    main=get('/branches/main')['commit']['sha']
    prs=get('/pulls?state=open&per_page=100')
    runs=get('/actions/runs?per_page=50')['workflow_runs']
    return dict(scope='bounded snapshot, not merge approval',main=main,prs=[dict(number=p['number'],head=p['head']['sha'],branch=p['head']['ref'],draft=p['draft']) for p in prs],
                pr_list_may_be_truncated=len(prs)==100,workflow_sample=[dict(id=r['id'],sha=r['head_sha'],status=r['status'],conclusion=r['conclusion']) for r in runs])


def merge_eligibility(pr, main, receipt, checks, required):
    """Pure fail-closed gate; trusted receipt and server-side enforcement still required."""
    reasons=[]
    head=pr.get('head',{}).get('sha')
    if pr.get('state')!='open' or pr.get('draft') is not False or pr.get('mergeable_state')!='clean':
        reasons.append('PR not clean and ready')
    if pr.get('base',{}).get('ref')!='main' or pr.get('base',{}).get('sha')!=main:
        reasons.append('base mismatch')
    if not head or receipt.get('head')!=head or receipt.get('base')!=main:
        reasons.append('review revision mismatch')
    if not all(receipt.get(k) is True for k in ('diff_reviewed','science_reviewed','security_reviewed','approvals_verified','protection_verified','current_main_tested')):
        reasons.append('missing review or protection evidence')
    if not required or not all(any(c.get('name')==n and c.get('sha')==head and c.get('status')=='completed' and c.get('conclusion')=='success' for c in checks) for n in required):
        reasons.append('required checks missing or unsuccessful')
    if any(c.get('sha')==head and (c.get('status')!='completed' or c.get('conclusion')!='success') for c in checks):
        reasons.append('unresolved observed check')
    return reasons


if __name__=='__main__':
    job=json.load(sys.stdin)
    result=audit(job['root'],job['payload']) if job['kind']=='audit' else monitor() if job['kind']=='github' else None
    if result is None:
        raise ValueError('unknown handler')
    print(json.dumps(result,allow_nan=False))
