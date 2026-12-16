"""Read-only obsolete CI candidate planner; never cancels a run."""
import json
from .worker import REPO, github_get

SAFE_PATHS={'.github/workflows/ci.yml','.github/workflows/documentation.yml'}


def candidates(prs,runs):
    current={p['number']:p['head']['sha'] for p in prs if p.get('state')=='open' and p.get('head',{}).get('repo',{}).get('full_name')==REPO}
    def key(r):
        associated=r.get('pull_requests') or []
        if r.get('event')!='pull_request' or r.get('path') not in SAFE_PATHS or len(associated)!=1 or (r.get('head_repository') or {}).get('full_name')!=REPO:
            return None
        return (associated[0]['number'],r.get('workflow_id'),r['path'])
    out=[]
    for old in runs:
        k=key(old)
        if not k or old.get('status')!='queued' or k[0] not in current or old.get('head_sha')==current[k[0]]:
            continue
        newer=[r for r in runs if key(r)==k and r['id']>old['id'] and r.get('head_sha')==current[k[0]] and (r.get('status') in ('queued','in_progress') or (r.get('status')=='completed' and r.get('conclusion')=='success'))]
        if newer:
            out.append(dict(obsolete_run=old['id'],replacement_run=max(r['id'] for r in newer),pr=k[0],workflow=k[2],old_sha=old['head_sha'],current_sha=current[k[0]]))
    return out


def main():
    prs=github_get('/pulls?state=open&per_page=100'); runs=github_get('/actions/runs?per_page=100')['workflow_runs']
    print(json.dumps(dict(scope='read-only candidates; recheck and obtain cancellation authority; sampled first page',candidates=candidates(prs,runs)),indent=2))


if __name__=='__main__': main()
