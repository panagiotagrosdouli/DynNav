"""Coordinator-only GitHub REST integration. Exact-head receipts are not AI self-approval."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.request
import urllib.parse

REPO='panagiotagrosdouli/DynNav'
BASE='https://api.github.com/repos/'+REPO


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise RuntimeError('unexpected GitHub redirect')


class GitHub:
    def __init__(self, token, interval=1.):
        if not token: raise ValueError('coordinator credential missing')
        self.token,self.interval,self.last=token,max(1.,interval),0.
        self.opener=urllib.request.build_opener(NoRedirect())

    def request(self,path,method='GET',body=None,diff=False):
        url=urllib.parse.urlsplit(path)
        if (not path.startswith('/') or path.startswith('//') or url.scheme or url.netloc or url.fragment
                or any(p in ('.','..') for p in urllib.parse.unquote(url.path).split('/'))
                or '\\' in path):
            raise ValueError('invalid repository-relative endpoint')
        time.sleep(max(0.,self.interval-(time.monotonic()-self.last)))
        headers={'Authorization':'Bearer '+self.token,'User-Agent':'dynnav-orchestrator',
                 'Accept':'application/vnd.github.diff' if diff else 'application/vnd.github+json',
                 'X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json'}
        try:
            with self.opener.open(urllib.request.Request(BASE+path,headers=headers,method=method,
                      data=json.dumps(body).encode() if body is not None else None),timeout=30) as resp:
                raw=resp.read(8_000_001)
                if len(raw)>8_000_000: raise RuntimeError('response exceeds audit limit')
                return raw if diff else json.loads(raw)
        finally: self.last=time.monotonic()

    def pages(self,path,key=None):
        result=[]
        for page in range(1,11):
            value=self.request(path+('&' if '?' in path else '?')+f'per_page=100&page={page}')
            rows=value[key] if key else value
            if not isinstance(rows,list): raise ValueError('unexpected collection')
            result.extend(rows)
            if len(rows)<100: return result
        raise RuntimeError('pagination incomplete; refuse merge')

    def congestion(self):
        return {s:self.request('/actions/runs?status='+s+'&per_page=1')['total_count'] for s in ('queued','in_progress')}


def inspect(api, number, receipt, policy):
    """Fetch live PR, diff, protections, exact SHA checks/reviews; fail closed."""
    if type(number) is not int or number<1: raise ValueError('invalid PR')
    p=api.request(f'/pulls/{number}'); h=p['head']['sha']; b=p['base']['sha']
    if not all(re.fullmatch(r'[0-9a-f]{40}',v) for v in (h,b)): raise ValueError('invalid SHA')
    diff=api.request(f'/pulls/{number}',diff=True)
    files=api.pages(f'/pulls/{number}/files')
    digest=hashlib.sha256(diff).hexdigest(); reasons=[]
    if (len(files)!=p['changed_files'] or not files or not diff
            or sum(line.startswith(b'diff --git ') for line in diff.splitlines())!=len(files)
            or any(not f.get('patch') for f in files)): reasons.append('incomplete diff/file inventory')
    if (p['state']!='open' or p['draft'] or p.get('merged') or p.get('mergeable') is not True
            or p.get('mergeable_state')!='clean' or p['base']['ref']!='main'
            or p['base']['repo']['full_name']!=REPO or p['head']['repo']['full_name']!=REPO): reasons.append('not a clean same-repository main candidate')
    if not p['head']['ref'].startswith('ultimate/'): reasons.append('branch outside approved runtime/agent prefix')
    if (receipt.get('pr')!=number or receipt.get('head')!=h or receipt.get('base')!=b or receipt.get('diff_sha256')!=digest
            or receipt.get('acceptance_verified') is not True or receipt.get('reviewer') not in policy['trusted_reviewers']): reasons.append('missing exact reviewed scientific acceptance receipt')
    current=api.request('/git/ref/heads/main')['object']['sha']
    if current!=b or api.request(f'/compare/{b}...{h}')['behind_by']!=0: reasons.append('base moved or head behind main')
    # Refuse inaccessible protection, absent checks, or non-strict status policy.
    protection=api.request('/branches/main/protection')
    rules=api.request('/rules/branches/main')
    required=protection.get('required_status_checks') or {}
    if required.get('strict') is not True or not protection.get('enforce_admins',{}).get('enabled'):
        reasons.append('strict protected-branch gate not verified')
    if any(r.get('type')=='merge_queue' for r in rules): reasons.append('native merge queue required')
    if not protection.get('required_pull_request_reviews'): reasons.append('mandatory review protection missing')
    expected=policy['required_checks']
    if not expected or any(type(v) is not int or v<1 for v in expected.values()): reasons.append('trusted check-source policy missing')
    required_names=set(required.get('contexts',[]))|{r['context'] for r in required.get('checks',[])}
    for r in rules:
        if r.get('type')=='required_status_checks':
            required_names|={x['context'] for x in r.get('parameters',{}).get('required_status_checks',[])}
    if not required_names or not required_names.issubset(expected): reasons.append('configured checks do not cover server requirements')
    for r in required.get('checks',[]):
        if r.get('app_id') not in (None,-1,expected.get(r['context'])): reasons.append('required check app mismatch')
    for r in rules:
        if r.get('type')=='required_status_checks':
            for x in r.get('parameters',{}).get('required_status_checks',[]):
                if x.get('integration_id') not in (None,expected.get(x['context'])): reasons.append('ruleset check app mismatch')
    checks=api.pages(f'/commits/{h}/check-runs?filter=latest','check_runs')
    statuses=api.pages(f'/commits/{h}/statuses')
    if any(x.get('head_sha')!=h or x.get('status')!='completed' or x.get('conclusion')!='success' for x in checks): reasons.append('non-success exact-head check')
    latest={}
    for x in statuses: latest.setdefault(x['context'],x['state'])
    if any(v!='success' for v in latest.values()): reasons.append('non-success commit status')
    for name,app in expected.items():
        matching=[x for x in checks if x['name']==name and (x.get('app') or {}).get('id')==app and x.get('head_sha')==h]
        if len(matching)!=1 or matching[0].get('conclusion')!='success': reasons.append('required check missing/ambiguous: '+name)
    reviews=api.pages(f'/pulls/{number}/reviews'); last={}
    for r in sorted(reviews,key=lambda r:r['id']):
        if r['state'] in ('APPROVED','CHANGES_REQUESTED','DISMISSED'): last[r['user']['login']]=r
    approved=[u for u,r in last.items() if r['state']=='APPROVED' and r['commit_id']==h and u in policy['trusted_reviewers'] and u!=p['user']['login']]
    if len(approved)<max(1,protection['required_pull_request_reviews'].get('required_approving_review_count',1) if protection.get('required_pull_request_reviews') else 1): reasons.append('independent exact-head approvals missing')
    if receipt.get('reviewer') not in approved: reasons.append('receipt reviewer lacks exact-head approval')
    if any(r['state']=='CHANGES_REQUESTED' for r in last.values()): reasons.append('unresolved change request')
    return {'pr':number,'head':h,'base':b,'diff_sha256':digest,'files':[f['filename'] for f in files],
            'eligible':not reasons,'reasons':reasons,'approved_by':approved}


def merge(api, number, receipt, policy):
    if policy.get('enable_merge') is not True or policy.get('non_bypass_credential_confirmed') is not True:
        raise RuntimeError('merge disabled; use a dedicated non-bypass credential')
    if sum(api.congestion().values())>policy['max_active_ci']: raise RuntimeError('CI capacity gate')
    audit=inspect(api,number,receipt,policy)
    if not audit['eligible']: return audit
    result=api.request(f'/pulls/{number}/merge','PUT',{'sha':audit['head'],'merge_method':'merge'})
    if result.get('merged') is not True: raise RuntimeError('GitHub refused merge')
    sha=result['sha']; current=api.request('/git/ref/heads/main')['object']['sha']
    audit.update(merged=True,merge_sha=sha,main=current,main_verified=(current==sha or api.request(f'/compare/{sha}...{current}')['behind_by']==0))
    return audit


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--policy',required=True); p.add_argument('--receipts',required=True)
    p.add_argument('--execute',action='store_true'); p.add_argument('--db'); p.add_argument('--config',default=str(Path(__file__).with_name('config.json'))); a=p.parse_args()
    policy=json.loads(Path(a.policy).read_text()); api=GitHub(os.environ.get('DYNNAV_COORDINATOR_TOKEN'))
    snapshot={'observed_at':time.time(),'congestion':api.congestion(),'pulls':[],'decisions':[]}
    prs=api.pages('/pulls?state=open&base=main')
    snapshot['pulls']=[{'number':p['number'],'head':p['head']['sha'],'branch':p['head']['ref'],'draft':p['draft']} for p in prs]
    for pr in prs:
        n=pr['number']; path=Path(a.receipts)/f'{n}.json'
        if not path.is_file(): continue
        try:
            receipt=json.loads(path.read_text()); result=(merge if a.execute else inspect)(api,n,receipt,policy)
            snapshot['decisions'].append(result)
            if result.get('merged'): break  # refresh main and receipts before another merge
        except Exception as exc:
            snapshot['decisions'].append({'pr':n,'blocked':type(exc).__name__})  # no secrets or untrusted payloads
    if a.db:
        from .runtime import load_config
        from .store import Store
        Store(a.db,load_config(a.config)).record_monitor(snapshot)
    print(json.dumps(snapshot,indent=2))


if __name__=='__main__': main()
