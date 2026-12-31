"""Repository-scoped GitHub discovery and conservative exact-head merge gate."""
import contextlib
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from .config import REPO,ROLES

@contextlib.contextmanager
def controller_lock(db):
    """One monitor/merge controller per local database, released by the OS on exit."""
    import fcntl
    from pathlib import Path
    lock=Path(str(Path(db).resolve())+'.github.lock')
    lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open('a') as handle:
        try: fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc: raise ValueError('Another GitHub controller is active') from exc
        try: yield
        finally: fcntl.flock(handle,fcntl.LOCK_UN)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class GitHub:
    def __init__(self, token):
        if not token: raise ValueError('Missing repository-scoped GitHub token')
        self.token=token;self.requests=0;self.last_request=0.0
        self.opener=urllib.request.build_opener(NoRedirect())

    def request(self,path,body=None,method='GET'):
        if not path.startswith('/repos/'+REPO+'/'): raise ValueError('Outside authorized repository')
        time.sleep(max(0.0,0.5-(time.monotonic()-self.last_request)));self.last_request=time.monotonic();self.requests+=1
        req=urllib.request.Request('https://api.github.com'+path,headers={'Authorization':'Bearer '+self.token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'dynnav-orchestrator'},data=None if body is None else json.dumps(body).encode(),method=method)
        if body is not None: req.add_header('Content-Type','application/json')
        with self.opener.open(req,timeout=20) as r: return json.load(r)

    def repo(self,path,**kwargs): return self.request('/repos/'+REPO+path,**kwargs)

    def pages(self,path,key=None):
        result=[]
        for page in range(1,21):
            suffix='&' if '?' in path else '?'
            data=self.repo(path+suffix+f'per_page=100&page={page}')
            batch=data[key] if key else data
            result.extend(batch)
            if len(batch)<100: return result
        raise ValueError('Pagination safety limit; refuse partial review')

    def discover(self): return self.pages('/pulls?state=open')

    def inspect(self,number):
        if type(number) is not int or number<1: raise ValueError('Invalid PR')
        p=self.repo(f'/pulls/{number}'); sha=p['head']['sha']
        if not re.fullmatch('[a-f0-9]{40}',sha): raise ValueError('Invalid head SHA')
        files=self.pages(f'/pulls/{number}/files')
        if len(files)!=p['changed_files'] or any('patch' not in f or sum(x.startswith('+') for x in f['patch'].splitlines())!=f['additions'] or sum(x.startswith('-') for x in f['patch'].splitlines())!=f['deletions'] for f in files): raise ValueError('Incomplete diff; manual review required')
        canonical=json.dumps([{k:f.get(k) for k in ('filename','previous_filename','status','sha','patch')} for f in files],sort_keys=True,separators=(',',':'))
        checks=self.pages(f'/commits/{sha}/check-runs?filter=latest','check_runs')
        statuses=self.pages(f'/commits/{sha}/statuses')
        reviews=self.pages(f'/pulls/{number}/reviews')
        base=self.repo('/branches/main')
        try: protection=self.repo('/branches/main/protection')
        except urllib.error.HTTPError as e:
            if e.code not in (403,404): raise
            protection=None
        # Re-read after pagination; no eligibility for moving refs.
        again=self.repo(f'/pulls/{number}')
        if again['head']['sha']!=sha or again['base']['sha']!=p['base']['sha']: raise ValueError('PR changed during inspection')
        return {'pr':again,'files':files,'diff_sha256':hashlib.sha256(canonical.encode()).hexdigest(),'checks':checks,'statuses':statuses,'reviews':reviews,'base':base,'protection':protection}


def review_bypass_denied(review_policy):
    """Require explicit empty allowances; missing or unfamiliar policy fails closed."""
    if not isinstance(review_policy,dict):
        return False
    allowances=review_policy.get('bypass_pull_request_allowances')
    return (isinstance(allowances,dict)
            and set(allowances)=={'users','teams','apps'}
            and all(isinstance(value,list) and not value for value in allowances.values()))


def eligibility(s,receipt,required):
    p=s['pr']; sha=p['head']['sha']; reasons=[]
    def need(ok,message):
        if not ok: reasons.append(message)
    need(p['state']=='open' and not p['draft'] and not p.get('merged') and p.get('mergeable') is True and p.get('mergeable_state')=='clean','PR not clean and mergeable')
    need(p['base']['ref']=='main' and p['base']['repo']['full_name'].lower()==REPO.lower() and p['head']['repo'] is not None and p['head']['repo']['full_name'].lower()==REPO.lower(),'Wrong repository or base')
    need(p['head']['ref'] in {r.branch for r in ROLES.values()},'Branch not registered')
    need(s['base']['protected'] is True and s['base']['commit']['sha']==p['base']['sha'],'Base protection or exact base unknown')
    need(bool(required) and all(isinstance(k,str) and k for k in required),'No explicit required check policy')
    protection=s.get('protection') or {}; status_policy=protection.get('required_status_checks') or {}; review_policy=protection.get('required_pull_request_reviews') or {}
    server_checks=status_policy.get('checks') or []
    server_names=set(status_policy.get('contexts') or [])|{c['context'] for c in server_checks}
    need(bool(server_names) and status_policy.get('strict') is True and review_policy.get('required_approving_review_count',0)>=1 and review_policy.get('dismiss_stale_reviews') is True and (protection.get('enforce_admins') or {}).get('enabled') is True,'Strict server-enforced checks and stale-review dismissal not verified')
    need(review_bypass_denied(review_policy),'Explicit empty review bypass allowances not verified')
    need(server_names.issubset(set(required)),'Configured check policy omits server-required contexts')
    need(receipt.get('number')==p['number'] and receipt.get('head')==sha and receipt.get('base')==p['base']['sha'] and receipt.get('diff_sha256')==s['diff_sha256'] and receipt.get('approved') is True,'Missing exact-diff independent review receipt')
    latest={}
    for c in s['checks']:
        key=c['name']; latest.setdefault(key,[]).append(c)
    need(all(len(latest.get(k,[]))==1 and latest[k][0]['head_sha']==sha and latest[k][0]['status']=='completed' and latest[k][0]['conclusion']=='success' for k in required),'Required exact-head checks not successful or ambiguous')
    need(all(c.get('app_id') in (None,-1) or (len(latest.get(c['context'],[]))==1 and (latest[c['context']][0].get('app') or {}).get('id')==c['app_id']) for c in server_checks),'Required check app identity mismatch')
    need(all(c['head_sha']==sha and c['status']=='completed' and c['conclusion']=='success' for c in s['checks']),'Pending or non-success check')
    contexts={}
    for status in sorted(s['statuses'],key=lambda x:x['id'],reverse=True): contexts.setdefault(status['context'],status['state'])
    need(all(v=='success' for v in contexts.values()),'Commit status not successful')
    reviews={}
    for r in sorted(s['reviews'],key=lambda x:x['id']):
        if r['state'] in ('APPROVED','CHANGES_REQUESTED','DISMISSED'): reviews[r['user']['login']]=r
    need(not any(r['state']=='CHANGES_REQUESTED' for r in reviews.values()),'Changes requested')
    reviewer=receipt.get('reviewer'); approval=reviews.get(reviewer,{})
    need(isinstance(reviewer,str) and reviewer.lower()!=p['user']['login'].lower() and approval.get('state')=='APPROVED' and approval.get('commit_id')==sha,'Independent exact-head GitHub approval missing')
    return reasons


def merge_if_eligible(client,number,receipt,required,*,authorized=False,stop=lambda:False):
    s=client.inspect(number); reasons=eligibility(s,receipt,required)
    if reasons or not authorized or stop(): return {'merged':False,'reasons':reasons or ['Live merge disabled or emergency stop active']}
    # Only use a non-bypass, repository-scoped merge identity. GitHub enforces rules/reviews.
    # The caller must explicitly attest this via authorized configuration; no auto approval.
    # Refresh the protection document as well as the base ref. A protected
    # boolean alone does not detect relaxed checks or newly added bypasses.
    # The remote API has no atomic comparison of base and policy: the server's
    # independently enforced non-bypass policy remains mandatory.
    try:
        protection_now=client.repo('/branches/main/protection')
    except urllib.error.HTTPError as e:
        if e.code not in (403,404): raise
        return {'merged':False,'reasons':['Current branch protection unavailable']}
    if not isinstance(protection_now,dict) or protection_now!=s['protection']:
        return {'merged':False,'reasons':['Branch protection changed or unavailable']}
    base_now=client.repo('/branches/main')
    if base_now.get('protected') is not True or base_now.get('commit',{}).get('sha')!=s['pr']['base']['sha'] or stop(): return {'merged':False,'reasons':['Base moved or emergency stop active']}
    result=client.repo(f'/pulls/{number}/merge',method='PUT',body={'sha':s['pr']['head']['sha'],'merge_method':'merge'})
    if not result.get('merged'): return result
    p=client.repo(f'/pulls/{number}'); main=client.repo('/branches/main')
    return {'merged':True,'merge_sha':result['sha'],'verified_current_main':p.get('merged') is True and main['commit']['sha']==result['sha'],'main_sha':main['commit']['sha']}


def monitor_once(client,queue,receipt_dir,required,*,authorized=False):
    """Poll actual repository metadata; only reviewed registered PRs enter merge evaluation."""
    from pathlib import Path
    start=client.requests
    try:
        pulls=client.discover();base=client.repo('/branches/main')
        runs=client.repo('/actions/runs?per_page=50')['workflow_runs']
        statuses={}
        for r in runs: statuses[r['status']]=statuses.get(r['status'],0)+1
        current={p['number']:p['head']['sha'] for p in pulls}
        obsolete=[r['id'] for r in runs if r['event']=='pull_request' and r['status'] in ('queued','pending','in_progress') and len(r.get('pull_requests',[]))==1 and r['pull_requests'][0]['number'] in current and r['pull_requests'][0].get('head',{}).get('sha')==r['head_sha'] and r['head_sha']!=current[r['pull_requests'][0]['number']]]
        queue.observe('github_open_prs',{'numbers':sorted(current)})
        queue.observe('github_ci',{'sample_size':len(runs),'statuses':statuses,'obsolete_candidates_not_cancelled':obsolete,'main_protected':base['protected'],'main_sha':base['commit']['sha']})
        for p in pulls:
            record={'head':p['head']['sha'],'branch':p['head']['ref'],'draft':p['draft'],'base':p['base']['ref'],'state':p['state'],'checks':'not inspected','merge':'not evaluated'}
            receipt=Path(receipt_dir)/f"{p['number']}.json"
            if p['head']['ref'] in {r.branch for r in ROLES.values()}:
                try:
                    sha=p['head']['sha']
                    if not re.fullmatch('[a-f0-9]{40}',sha): raise ValueError('Invalid head SHA')
                    checks=client.pages(f'/commits/{sha}/check-runs?filter=latest','check_runs')
                    record['checks']=[{k:c.get(k) for k in ('name','head_sha','status','conclusion')} for c in checks]
                    if not p['draft'] and receipt.is_file():
                        result=merge_if_eligible(client,p['number'],json.loads(receipt.read_text()),required,authorized=authorized,stop=queue.is_stopped)
                        record['merge']=result
                except (ValueError,KeyError,TypeError,AttributeError,urllib.error.HTTPError) as exc:
                    record['merge']={'merged':False,'error':type(exc).__name__}
                    if isinstance(exc,urllib.error.HTTPError) and exc.code in (403,429):
                        queue.record_pull(p['number'],record);raise
            queue.record_pull(p['number'],record)
    finally: queue.record_api(client.requests-start)
