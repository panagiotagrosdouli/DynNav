"""Opt-in, exact-revision reviewed merge driver. Never a source of approval."""
import argparse
import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path
from .worker import REPO, NoRedirect, github_get, merge_eligibility


def digest_files(files):
    if not files or len(files)>100:
        raise ValueError('unsupported file count')
    for f in files:
        patch=f.get('patch')
        if not isinstance(patch,str):
            raise ValueError('missing text diff')
        lines=patch.splitlines()
        if sum(l.startswith('+') for l in lines)!=f['additions'] or sum(l.startswith('-') for l in lines)!=f['deletions']:
            raise ValueError('incomplete diff')
    return hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def inspect(number,receipt,get=github_get):
    if type(number) is not int or number<1:
        raise ValueError('invalid PR number')
    pr=get(f'/pulls/{number}'); main=get('/branches/main')['commit']['sha']; head=pr['head']['sha']
    if not re.fullmatch('[a-f0-9]{40}',head) or not re.fullmatch('[a-f0-9]{40}',main):
        raise ValueError('invalid SHA')
    if pr['head']['repo']['full_name']!=REPO or pr['base']['repo']['full_name']!=REPO:
        raise ValueError('foreign repository')
    files=get(f'/pulls/{number}/files?per_page=100')
    if len(files)!=pr['changed_files']:
        raise ValueError('incomplete file list')
    diff=digest_files(files)
    if receipt.get('diff_sha256')!=diff:
        raise ValueError('reviewed diff mismatch; observed digest '+diff)
    protection=get('/branches/main/protection')
    policy=protection.get('required_status_checks') or {}
    reviews=protection.get('required_pull_request_reviews') or {}
    bypass=reviews.get('bypass_pull_request_allowances') or {}
    if policy.get('strict') is not True or (protection.get('enforce_admins') or {}).get('enabled') is not True or reviews.get('required_approving_review_count',0)<1 or any(bypass.values()):
        raise ValueError('strict server checks, enforced reviews and no review bypass required')
    submitted=get(f'/pulls/{number}/reviews?per_page=100')
    if len(submitted)>=100:
        raise ValueError('review list potentially truncated')
    latest={}
    for r in submitted:
        if r['state'] in ('APPROVED','CHANGES_REQUESTED','DISMISSED'):
            latest[r['user']['login']]=r
    approved=[r for login,r in latest.items() if login!=pr['user']['login'] and r['state']=='APPROVED' and r.get('commit_id')==head]
    if len(approved)<reviews['required_approving_review_count'] or any(r['state']=='CHANGES_REQUESTED' for r in latest.values()):
        raise ValueError('current independent review approval missing')
    if get(f'/compare/{main}...{head}')['behind_by']!=0:
        raise ValueError('head is not current with main')
    checks=get(f'/commits/{head}/check-runs?per_page=100&filter=latest')
    statuses=get(f'/commits/{head}/status?per_page=100')
    if checks['total_count']!=len(checks['check_runs']) or statuses['total_count']!=len(statuses['statuses']):
        raise ValueError('incomplete check list')
    rows=[dict(name=c['name'],sha=c['head_sha'],status=c['status'],conclusion=c['conclusion']) for c in checks['check_runs']]
    rows += [dict(name=c['context'],sha=head,status='completed' if c['state']!='pending' else 'queued',conclusion=c['state']) for c in statuses['statuses']]
    required=set(policy.get('contexts',[]))|{x['context'] for x in policy.get('checks',[])}|set(receipt.get('required_checks',[]))
    if not (policy.get('contexts') or policy.get('checks')) or not receipt.get('required_checks'):
        raise ValueError('server and project check lists must be nonempty')
    reasons=merge_eligibility(pr,main,receipt,rows,required)
    return dict(number=number,main=main,head=head,diff_sha256=diff,reasons=reasons,eligible=not reasons)


def merge_request(number,head):
    token=os.environ.get('DYNNAV_GITHUB_MERGE_TOKEN')
    if not token:
        raise ValueError('separate non-bypass merge token required')
    body=json.dumps(dict(sha=head,merge_method='merge')).encode()
    req=urllib.request.Request(f'https://api.github.com/repos/{REPO}/pulls/{number}/merge',data=body,method='PUT',headers={
        'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':'application/json','User-Agent':'dynnav-orchestrator'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=20) as r:
        return json.load(r)


def reviewed_merge(number,receipt,*,apply=False,get=github_get,put=merge_request):
    report=inspect(number,receipt,get)
    if not apply or not report['eligible']:
        return report|{'merged':False}
    # Strict server protections are essential because REST merge pins head, not base.
    if get('/branches/main')['commit']['sha']!=report['main'] or get(f'/pulls/{number}')['head']['sha']!=report['head']:
        return report|{'merged':False,'eligible':False,'reasons':['revision moved']}
    result=put(number,report['head'])
    if result.get('merged') is not True:
        return report|{'merged':False,'reasons':['server refused merge']}
    main=get('/branches/main')['commit']['sha']
    return report|{'merged':True,'merge_sha':result.get('sha'),'observed_main':main,
                   'main_matches_merge':main==result.get('sha'),'post_merge_ci':'not verified'}


def main():
    p=argparse.ArgumentParser(); p.add_argument('number',type=int); p.add_argument('receipt',type=Path); p.add_argument('--apply',action='store_true'); a=p.parse_args()
    print(json.dumps(reviewed_merge(a.number,json.loads(a.receipt.read_text()),apply=a.apply),indent=2))


if __name__=='__main__': main()
