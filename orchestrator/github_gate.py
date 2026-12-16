"""Read exact-head PR evidence; only a separate coordinator may authorize a merge.

No tokens are supplied to workers. The server remains the final policy authority.
"""
import hashlib
import json
import re
import time
from urllib.request import Request, build_opener, HTTPRedirectHandler

REPO = 'panagiotagrosdouli/DynNav'
API = 'https://api.github.com'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class GitHub:
    def __init__(self, token):
        if not token:
            raise ValueError('coordinator token missing')
        self.token, self.last = token, 0.0
        self.opener = build_opener(NoRedirect())

    def request(self, method, path, body=None):
        if not path.startswith(('/repos/'+REPO+'/', '/graphql')) or path.startswith('//'):
            raise ValueError('repository boundary')
        time.sleep(max(0, 1-(time.monotonic()-self.last)))
        self.last = time.monotonic()
        req = Request(API+path, method=method, data=json.dumps(body).encode() if body is not None else None,
                      headers={'Authorization':'Bearer '+self.token, 'Accept':'application/vnd.github+json',
                               'X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json'})
        with self.opener.open(req,timeout=20) as r:
            data = r.read(16*1024*1024+1)
        if len(data)>16*1024*1024:
            raise ValueError('oversized response')
        return json.loads(data)

    def get(self, suffix):
        return self.request('GET','/repos/'+REPO+'/'+suffix)

    def pages(self, suffix, key=None):
        result=[]
        for page in range(1,21):
            raw=self.get(suffix+('&' if '?' in suffix else '?')+f'per_page=100&page={page}')
            batch=raw[key] if key else raw
            result.extend(batch)
            if len(batch)<100:
                return result
        raise ValueError('pagination limit; review incomplete')

    def inspect(self, number):
        if type(number) is not int or number<1:
            raise ValueError('invalid PR number')
        pr=self.get(f'pulls/{number}')
        sha=pr['head']['sha']
        files=self.pages(f'pulls/{number}/files')
        if len(files)!=pr['changed_files'] or not files or any('patch' not in f for f in files):
            raise ValueError('incomplete or binary diff: manual review required')
        # GitHub REST patches can be truncated. Restrict auto-merge candidates to small
        # text diffs with matching added/removed line counts (renames need review).
        for f in files:
            lines=f['patch'].splitlines()
            if (f['status'] not in ('added','modified','removed') or
                    sum(l.startswith('+') for l in lines)!=f['additions'] or
                    sum(l.startswith('-') for l in lines)!=f['deletions']):
                raise ValueError('unsupported/truncated diff')
        checks=self.pages(f'commits/{sha}/check-runs?filter=latest','check_runs')
        statuses=self.pages(f'commits/{sha}/statuses')
        query='''query($n:Int!){repository(owner:"panagiotagrosdouli",name:"DynNav"){
          pullRequest(number:$n){headRefOid baseRefOid mergeStateStatus reviewDecision isDraft state}}}'''
        gql=self.request('POST','/graphql',{'query':query,'variables':{'n':number}})
        if gql.get('errors'):
            raise ValueError('GitHub GraphQL policy status unavailable')
        gate=gql['data']['repository']['pullRequest']
        latest=self.get(f'pulls/{number}')
        if latest['head']['sha']!=sha or gate['headRefOid']!=sha or latest['base']['sha']!=gate['baseRefOid']:
            raise ValueError('PR changed during inspection')
        digest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        return {'number':number,'head':sha,'base':gate['baseRefOid'],'branch':pr['head']['ref'],
                'same_repo':pr['head']['repo'] is not None and pr['head']['repo']['full_name']==REPO,
                'target':pr['base']['ref'],'gate':gate,'checks':checks,'statuses':statuses,
                'diff_sha256':digest,'files':files}

    def discover(self):
        return [{'number':p['number'],'head':p['head']['sha'],'draft':p['draft']}
                for p in self.pages('pulls?state=open&base=main')]

    def merge(self, number, receipt, required_checks, *, enabled=False):
        if not enabled:
            raise ValueError('merge disabled')
        evidence=self.inspect(number)
        reasons=eligibility(evidence,receipt,required_checks)
        if reasons:
            raise ValueError('; '.join(reasons))
        # Require explicit server-side protection, including a strict up-to-date
        # check rule. If the read is forbidden, leave merge disabled. A rule-set-only
        # repository needs a separately reviewed equivalent adapter.
        protection=self.get('branches/main/protection')
        required=protection.get('required_status_checks') or {}
        reviews=protection.get('required_pull_request_reviews') or {}
        enforced=protection.get('enforce_admins') or {}
        server_checks={(c['context'],c.get('app_id')) for c in required.get('checks',[])}
        if (required.get('strict') is not True or not server_checks or
                not server_checks.issubset({tuple(c) for c in required_checks}) or
                reviews.get('required_approving_review_count',0)<1 or
                reviews.get('dismiss_stale_reviews') is not True or enforced.get('enabled') is not True or
                any((reviews.get('bypass_pull_request_allowances') or {}).values()) or
                not set(required.get('contexts',[])).issubset({name for name,_ in server_checks})):
            raise ValueError('strict server-side protection not verified')
        if self.get('branches/main')['commit']['sha']!=evidence['base']:
            raise ValueError('base changed since review')
        # Exact head check on server; never use admin bypass or force push.
        merged=self.request('PUT',f'/repos/{REPO}/pulls/{number}/merge',
                            {'sha':evidence['head'],'merge_method':'squash'})
        if not merged.get('merged'):
            raise ValueError('GitHub did not accept merge')
        latest=self.get(f'pulls/{number}')
        main=self.get('branches/main')['commit']['sha']
        if not latest.get('merged') or latest.get('merge_commit_sha')!=merged.get('sha'):
            raise ValueError('merge response not confirmed; reconcile before retry')
        return {'merge_sha':merged['sha'],'observed_main':main,
                'post_merge_ci':'not_verified'}


def eligibility(e, receipt, required_checks):
    """Strict subset of eligible PRs; reject unknown evidence, no inferred approval."""
    reasons=[]
    if (not e['same_repo'] or e['target']!='main' or not e['branch'].startswith('ultimate/') or
            e['gate']['state']!='OPEN' or e['gate']['isDraft'] or
            e['gate']['mergeStateStatus']!='CLEAN' or e['gate']['reviewDecision']!='APPROVED'):
        reasons.append('GitHub state/review gate not satisfied')
    if any(receipt.get(k)!=e[k] for k in ('number','head','base','diff_sha256')) or receipt.get('approved') is not True:
        reasons.append('missing exact-head/base/diff coordinator review receipt')
    if not required_checks:
        reasons.append('required check allowlist missing')
    # Match both name and trusted App ID. Missing, duplicate, pending or failed
    # checks are conservative blockers. Legacy status contexts are not sufficient.
    for name, app_id in required_checks:
        rows=[c for c in e['checks'] if c['name']==name and c.get('app',{}).get('id')==app_id]
        if len(rows)!=1 or rows[0].get('head_sha')!=e['head'] or rows[0].get('conclusion')!='success' or rows[0].get('status')!='completed':
            reasons.append('required check not successful: '+name)
    if any(c.get('status')!='completed' or c.get('conclusion') not in ('success','neutral','skipped') for c in e['checks']):
        reasons.append('unfinished/failed check exists')
    latest={}
    for status in e['statuses']:
        latest.setdefault(status['context'],status['state'])
    if any(s!='success' for s in latest.values()):
        reasons.append('unfinished/failed legacy status exists')
    return reasons
