"""Conservative GitHub read/merge adapter. No CI dispatch, cancellation or bypass."""
import argparse
import base64
import hashlib
import fcntl
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from runtime import Queue, AGENTS

REPO='panagiotagrosdouli/DynNav'
BASE='https://api.github.com/repos/'+REPO
SHA=re.compile(r'[0-9a-f]{40}')

class GitHub:
    def __init__(self, token, delay=.5):
        if not token: raise ValueError('dedicated GitHub token required')
        self.token=token; self.delay=delay; self.last=0

    def call(self,path,method='GET',data=None,accept='application/vnd.github+json'):
        if not path.startswith('/') or path.startswith('//') or '\n' in path: raise ValueError('invalid path')
        time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
        self.last=time.monotonic()
        req=urllib.request.Request(BASE+path,method=method,data=None if data is None else json.dumps(data).encode(),headers={'Authorization':'Bearer '+self.token,'Accept':accept,'X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'DynNav-orchestrator'})
        # Do not retry writes or send token on a redirect.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs): return None
        with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as r:
            raw=r.read(8_000_001)
            if len(raw)>8_000_000: raise ValueError('response too large')
        return json.loads(raw) if accept=='application/vnd.github+json' else raw

    def pages(self,path,key=None):
        out=[]
        for p in range(1,21):
            r=self.call(path+('&' if '?' in path else '?')+f'per_page=100&page={p}')
            batch=r[key] if key else r
            out.extend(batch)
            if len(batch)<100:
                if key and r.get('total_count',len(out))>len(out): raise ValueError('incomplete pagination')
                return out
        raise ValueError('pagination limit; fail closed')

    def inventory(self):
        prs=self.pages('/pulls?state=open')
        sample=self.call('/actions/runs?per_page=100')['workflow_runs']
        heads={p['number']:p['head']['sha'] for p in prs}
        counts={}
        obsolete=[]
        for r in sample:
            status=r['conclusion'] or r['status']; counts[status]=counts.get(status,0)+1
            associated=r.get('pull_requests',[])
            if r['event']=='pull_request' and r['status'] in ('queued','in_progress','pending') and len(associated)==1:
                n=associated[0]['number']
                if n in heads and heads[n]!=r['head_sha']:
                    obsolete.append({'run':r['id'],'pr':n,'old_head':r['head_sha'],'current_head':heads[n]})
        agents=[]; registry=None
        for a in AGENTS:
            row={'agent':a['id'],'branch':a['existing_branch'],'runtime_status':'unknown'}
            try:
                sha=self.call('/git/ref/heads/'+a['existing_branch'])['object']['sha']; row['head']=sha
                path=f"docs/agents/AGENT_{a['id']:02d}_STATE.md"
                state=self.call(f'/contents/{path}?ref={sha}')
                payload=base64.b64decode(state['content']); actual=hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload).hexdigest()
                if actual!=state['sha']: raise ValueError('state blob mismatch')
                row['state_blob']=actual; row['state_status']='available'; row['state_bytes']=len(payload)
                if a['id']==12:
                    r=self.call(f'/contents/configs/agents/task_registry.json?ref={sha}')
                    registry=json.loads(base64.b64decode(r['content'])); row['registry_blob']=r['sha']
            except urllib.error.HTTPError as e:
                if e.code!=404: raise
                row['state_status']='not_found'
            agents.append(row)
        return {'observed_at':time.time(),'agents':agents,'scientific_gates':None if registry is None else registry.get('contribution_acceptance'),'main':self.call('/branches/main')['commit']['sha'],'ci_sample_counts':counts,'obsolete_pr_run_candidates_review_only':obsolete,'prs':[{'number':p['number'],'head':p['head']['sha'],'base':p['base']['ref'],'draft':p['draft'],'title':p['title']} for p in prs]}

    def packet(self,n):
        if type(n) is not int or n<1: raise ValueError('PR number')
        p=self.call(f'/pulls/{n}'); head=p['head']['sha']; main=self.call('/branches/main')['commit']['sha']
        if not SHA.fullmatch(head) or not SHA.fullmatch(main): raise ValueError('invalid SHA')
        diff=self.call(f'/pulls/{n}',accept='application/vnd.github.diff')
        files=self.pages(f'/pulls/{n}/files')
        if len(files)!=p['changed_files'] or not diff: raise ValueError('incomplete diff')
        runs=self.pages(f'/actions/runs?head_sha={head}&event=pull_request','workflow_runs')
        checks=self.pages(f'/commits/{head}/check-runs','check_runs')
        statuses=self.pages(f'/commits/{head}/statuses')
        reviews=self.pages(f'/pulls/{n}/reviews')
        cmp=self.call(f'/compare/{main}...{head}')
        # Re-read refs after collection. A moving target is never certified.
        if self.call(f'/pulls/{n}')['head']['sha']!=head or self.call('/branches/main')['commit']['sha']!=main: raise ValueError('refs changed')
        return {'pr':p,'head':head,'main':main,'diff_sha256':hashlib.sha256(diff).hexdigest(),'diff':diff.decode('utf-8'),'files':[x['filename'] for x in files],'runs':runs,'checks':checks,'statuses':statuses,'reviews':reviews,'behind':cmp['behind_by']}


def eligibility(p, receipt, required, reviewers):
    """Receipt is trusted operator-owned independent semantic review, never PR text."""
    reasons=[]; pr=p['pr']; head=p['head']; main=p['main']
    if pr['state']!='open' or pr['draft'] or pr['base']['ref']!='main' or pr['head']['repo']['full_name']!=REPO or pr.get('mergeable') is not True: reasons.append('PR not eligible')
    if p['behind']!=0 or pr['base']['sha']!=main: reasons.append('main compatibility not tested')
    if any(receipt.get(k)!=p[k] for k in ('head','main','diff_sha256')) or receipt.get('pr')!=pr['number'] or receipt.get('semantic_review')!='pass' or receipt.get('scientific_review')!='pass' or receipt.get('security_review')!='pass' or receipt.get('evidence_review')!='pass' or receipt.get('regression_review')!='pass': reasons.append('missing exact independent review receipt')
    latest={}
    for r in sorted(p['reviews'],key=lambda r:r['id']):
        if r['state'] in ('APPROVED','CHANGES_REQUESTED','DISMISSED'): latest[r['user']['login']]=r
    author=pr['user']['login']
    if any(r['state']=='CHANGES_REQUESTED' for r in latest.values()): reasons.append('changes requested')
    if not any(login in reviewers and login!=author and r['state']=='APPROVED' and r.get('commit_id')==head for login,r in latest.items()): reasons.append('independent exact-head GitHub approval missing')
    if pr.get('requested_reviewers') or pr.get('requested_teams'): reasons.append('pending reviewer requests')
    # Conservative: require every observed latest PR workflow/check/status to succeed.
    # Any skipped/neutral/failing context blocks; no Vercel quota exception here.
    def newest(rows,key,order):
        out={}
        for r in sorted(rows,key=order): out[key(r)]=r
        return list(out.values())
    runs=newest(p['runs'],lambda r:r['workflow_id'],lambda r:(r['run_number'],r['run_attempt']))
    if not runs or any(r['head_sha']!=head or r['status']!='completed' or r['conclusion']!='success' for r in runs): reasons.append('workflow failure or pending')
    checks=newest(p['checks'],lambda r:(r['name'],r['app']['id']),lambda r:r['id'])
    names={r['name'] for r in checks if r['head_sha']==head and r['status']=='completed' and r['conclusion']=='success'}
    if not required or not set(required)<=names or any(r['head_sha']!=head or r['status']!='completed' or r['conclusion']!='success' for r in checks): reasons.append('required check missing or not successful')
    if any(r['state']!='success' for r in newest(p['statuses'],lambda r:r['context'],lambda r:r['id'])): reasons.append('commit status not successful')
    return reasons


def merge(g,n,receipt,required,reviewers,apply=False,stopped=lambda:False):
    p=g.packet(n); reasons=eligibility(p,receipt,required,reviewers)
    if reasons or not apply: return {'eligible':not reasons,'merged':False,'reasons':reasons,'head':p['head'],'main':p['main']}
    # Actual GitHub permissions/protections remain authoritative. Operator must use
    # a dedicated non-bypass identity; refuse unknown rule/protection state.
    branch=g.call('/branches/main'); rules=g.call('/rules/branches/main')
    if branch['commit']['sha']!=p['main'] or branch['protected'] is not True or not rules: raise ValueError('protected main and visible active rules required for unattended merge')
    if not {'required_status_checks','pull_request'}<={r.get('type') for r in rules}: raise ValueError('active required check and review rules required')
    if any(r.get('type')=='merge_queue' for r in rules): raise ValueError('merge queue must be used instead')
    if g.call(f'/pulls/{n}')['head']['sha']!=p['head'] or g.call('/branches/main')['commit']['sha']!=p['main']: raise ValueError('refs changed before merge')
    if stopped(): raise RuntimeError('emergency stop')
    result=g.call(f'/pulls/{n}/merge','PUT',{'sha':p['head'],'merge_method':'merge'})
    if result.get('merged') is not True: raise RuntimeError('merge not confirmed')
    actual=g.call('/branches/main')['commit']['sha']; final=g.call(f'/pulls/{n}')
    if actual!=result['sha'] or not final.get('merged') or final.get('merge_commit_sha')!=actual: raise RuntimeError('merge reconciliation required; do not retry')
    return {'eligible':True,'merged':True,'sha':actual,'post_merge_ci':'not yet verified'}


def main_checks(g, sha, required_workflows):
    runs=g.pages(f'/actions/runs?head_sha={sha}&event=push','workflow_runs')
    latest={}
    for r in sorted(runs,key=lambda r:(r['run_number'],r['run_attempt'])): latest[r['name']]=r
    return bool(required_workflows) and set(required_workflows)<=set(latest) and all(r['head_sha']==sha and r['status']=='completed' and r['conclusion']=='success' for r in latest.values())


def cycle(g, directory, policy, apply=False, stopped=lambda:False):
    directory.mkdir(parents=True,exist_ok=True)
    with (directory/'cycle.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        state=g.inventory(); state['decisions']=[]
        state['post_merge_main_checks']=main_checks(g,state['main'],policy.get('post_merge_workflows',[]))
        # Unattended writes require a verified current main and active operator controls.
        apply=apply and state['post_merge_main_checks'] and not stopped()
        for pr in state['prs'][:100]:
            if pr['draft'] or pr['base']!='main': continue
            n=pr['number']; receipt=directory/f'{n}.json'
            if not receipt.is_file():
                state['decisions'].append({'pr':n,'eligible':False,'reason':'independent review receipt missing'}); continue
            result=merge(g,n,json.loads(receipt.read_text()),policy['required_checks'],policy['reviewers'],apply,stopped)
            state['decisions'].append(dict(result,pr=n))
            # One merge per cycle, then re-pin and wait for post-merge checks.
            if result['merged']: break
        temp=directory/'snapshot.tmp'; temp.write_text(json.dumps(state,indent=2)); temp.replace(directory/'snapshot.json')
        return state


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('action',choices=['inventory','packet','merge','cycle']); parser.add_argument('--pr',type=int); parser.add_argument('--policy',type=Path); parser.add_argument('--receipt',type=Path); parser.add_argument('--apply',action='store_true'); parser.add_argument('--directory',type=Path); parser.add_argument('--db',type=Path); a=parser.parse_args()
    g=GitHub(os.environ.get('DYNNAV_GITHUB_TOKEN'))
    if a.apply and not a.db: parser.error('apply requires shared emergency-stop database')
    if a.apply and not a.db.is_file(): parser.error('existing runtime database required')
    stopped=lambda: bool(a.db and Queue(a.db).snapshot()['control'][0]['stopped'])
    if a.action=='inventory': result=g.inventory()
    elif a.action=='packet': result=g.packet(a.pr)
    elif a.action=='cycle':
        policy=json.loads(a.policy.read_text()); result=cycle(g,a.directory,policy,a.apply and policy.get('merge_enabled') is True,stopped)
    else:
        policy=json.loads(a.policy.read_text()); result=merge(g,a.pr,json.loads(a.receipt.read_text()),policy['required_checks'],policy['reviewers'],a.apply and policy.get('merge_enabled') is True and main_checks(g,g.call('/branches/main')['commit']['sha'],policy.get('post_merge_workflows',[])),stopped)
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
