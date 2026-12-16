"""Exact-head inspection and explicitly authorized coordinator-only merge."""
import argparse
import hashlib
import json
import os
import re
import urllib.request
import urllib.error

REPO='panagiotagrosdouli/DynNav'


def evaluate(pr, main, reviews, checks, policy, diff):
    """Policy must be from trusted operator configuration, not PR text."""
    reasons=[]
    head=pr.get('head',{}).get('sha')
    if pr.get('state')!='open' or pr.get('draft') or pr.get('mergeable_state')!='clean':
        reasons.append('PR not open, ready and clean')
    if pr.get('base',{}).get('ref')!='main' or pr.get('base',{}).get('sha')!=main:
        reasons.append('base not current main')
    if pr.get('head',{}).get('repo',{}).get('full_name')!=REPO:
        reasons.append('head not in authorized repository')
    if not isinstance(head,str) or not re.fullmatch(r'[0-9a-f]{40}',head):
        reasons.append('invalid head')
    if policy.get('reviewed_head')!=head or policy.get('reviewed_diff_sha256')!=hashlib.sha256(diff).hexdigest() or not diff:
        reasons.append('missing exact-head independently reviewed diff')
    required=set(policy.get('required_checks',[]))
    if not required or not policy.get('protection_verified'):
        reasons.append('mandatory protection/check policy unverified')
    if any(not any(c.get('name')==name and c.get('head_sha')==head and c.get('conclusion')=='success' and c.get('status')=='completed' for c in checks) for name in required):
        reasons.append('required checks missing or not successful at head')
    if any(c.get('head_sha')!=head or c.get('status')!='completed' or c.get('conclusion') not in ('success','neutral','skipped') for c in checks):
        reasons.append('check pending, failed or mismatched')
    author=pr.get('user',{}).get('login')
    latest={}
    for r in sorted(reviews,key=lambda r:r.get('id',0)):
        if r.get('state') in ('APPROVED','CHANGES_REQUESTED','DISMISSED'):
            latest[r.get('user',{}).get('login')]=r
    approved={u for u,r in latest.items() if u and u!=author and r.get('state')=='APPROVED' and r.get('commit_id')==head}
    trusted=set(policy.get('trusted_reviewers',[]))
    if not trusted or len(approved.intersection(trusted)) < max(1, int(policy.get('min_approvals',1))) or any(r.get('state')=='CHANGES_REQUESTED' for r in latest.values()):
        reasons.append('independent exact-head approval missing or changes requested')
    if not policy.get('scientific_gates_verified'):
        reasons.append('scientific gates not verified')
    return {'eligible_for_coordinator_review':not reasons,'head':head,'reasons':reasons,'automatic_merge_enabled':False}


def request(path, token, accept='application/vnd.github+json', *, merge_body=None):
    # Fixed origin/repository; do not follow redirects with credentials.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    if not path.startswith('/') or '://' in path:
        raise ValueError('invalid endpoint')
    if merge_body is not None and not re.fullmatch(r'/pulls/[1-9][0-9]*/merge',path):
        raise ValueError('unsupported write endpoint')
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+path,headers={'Accept':accept,'Authorization':'Bearer '+token,'Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'dynnav-orchestrator'},data=None if merge_body is None else json.dumps(merge_body).encode(),method='GET' if merge_body is None else 'PUT')
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as response:
        data=response.read(8_000_001)
        if len(data)>8_000_000 or 'rel="next"' in response.headers.get('Link',''):
            raise ValueError('incomplete page or oversized evidence; fail closed')
        return data


def inspect(number,policy,token):
    if type(number) is not int or number<1:
        raise ValueError('invalid PR number')
    get=lambda path:json.loads(request(path,token))
    pr=get(f'/pulls/{number}')
    branch=get('/branches/main')
    main=branch['commit']['sha']
    head=pr['head']['sha']
    reviews=get(f'/pulls/{number}/reviews?per_page=100')
    checks=get(f'/commits/{head}/check-runs?per_page=100')
    if checks['total_count']!=len(checks['check_runs']):
        raise ValueError('incomplete check runs')
    diff=request(f'/pulls/{number}',token,'application/vnd.github.diff')
    # Detect changed PR during collection. GitHub status/ruleset checks still need human audit.
    current=get(f'/pulls/{number}')
    if current['head']['sha']!=head or current['base']['sha']!=pr['base']['sha']:
        raise ValueError('PR changed during inspection')
    policy=dict(policy)
    policy['protection_verified']=False
    if branch.get('protected') is True:
        try:
            protection=get('/branches/main/protection')
        except urllib.error.HTTPError as exc:
            if exc.code not in (403,404):
                raise
        else:
            statuses=protection.get('required_status_checks') or {}
            approval=protection.get('required_pull_request_reviews') or {}
            required=set(statuses.get('contexts',[])) | {c['context'] for c in statuses.get('checks',[])}
            bypass=approval.get('bypass_pull_request_allowances') or {}
            policy['protection_verified']=bool(required and statuses.get('strict') is True and protection.get('enforce_admins',{}).get('enabled') is True and approval.get('required_approving_review_count',0)>=1 and approval.get('dismiss_stale_reviews') is True and not any(bypass.values()))
            policy['required_checks']=sorted(required | set(policy.get('required_checks',[])))
            policy['min_approvals']=max(1,approval.get('required_approving_review_count',0),int(policy.get('min_approvals',1)))
    result=evaluate(pr,main,reviews,checks['check_runs'],policy,diff)
    result['diff_sha256']=hashlib.sha256(diff).hexdigest()
    return result


def execute_merge(number, policy, token):
    # Separate privileged entry point; never called by the worker supervisor.
    if os.environ.get('DYNNAV_ENABLE_MERGE') != '1' or policy.get('allow_merge') is not True or policy.get('pr_number') != number:
        raise PermissionError('explicit coordinator authorization required')
    result=inspect(number,policy,token)
    head=result['head']
    if not result['eligible_for_coordinator_review'] or head!=policy.get('expected_head'):
        raise PermissionError('merge eligibility or exact head not verified')
    reply=json.loads(request(f'/pulls/{number}/merge',token,merge_body={'sha':head,'merge_method':'merge'}))
    if reply.get('merged') is not True or not re.fullmatch(r'[0-9a-f]{40}',reply.get('sha') or ''):
        raise RuntimeError('merge not confirmed; inspect GitHub before any retry')
    merged=reply['sha']
    pr=json.loads(request(f'/pulls/{number}',token))
    comparison=json.loads(request(f'/compare/{merged}...main',token))
    if pr.get('merged') is not True or pr.get('merge_commit_sha')!=merged or comparison.get('status') not in ('identical','ahead'):
        raise RuntimeError('post-merge verification uncertain; do not retry automatically')
    return {'merged':True,'merge_commit':merged,'head':head,'pr_number':number}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('pr',type=int)
    p.add_argument('--policy',required=True)
    p.add_argument('--execute-merge',action='store_true')
    a=p.parse_args()
    token=os.environ.get('DYNNAV_GITHUB_MERGE_TOKEN' if a.execute_merge else 'DYNNAV_GITHUB_READ_TOKEN')
    if not token:
        p.error('dedicated DynNav GitHub credential required')
    with open(a.policy) as f:
        policy=json.load(f)
    action=execute_merge if a.execute_merge else inspect
    print(json.dumps(action(a.pr,policy,token),indent=2))


if __name__=='__main__':
    main()
