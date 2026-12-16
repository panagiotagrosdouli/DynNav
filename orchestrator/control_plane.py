"""Local authenticated monitoring and fail-closed GitHub integration."""
import argparse
import hashlib
import hmac
import json
import os
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from orchestrator.runtime import Queue, REPO

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class GitHub:
    def __init__(self, token):
        if not token: raise ValueError('repository-scoped credential required')
        self.token=token
        self.opener=urllib.request.build_opener(NoRedirect())
        self.last=0

    def request(self, path, method='GET', data=None, diff=False):
        if not path.startswith('/') or '://' in path or '..' in path: raise ValueError('invalid endpoint')
        time.sleep(max(0,1-(time.monotonic()-self.last)))
        self.last=time.monotonic()
        req=urllib.request.Request('https://api.github.com/repos/'+REPO+path,method=method,
            data=json.dumps(data).encode() if data is not None else None,
            headers={'Authorization':'Bearer '+self.token,'Accept':'application/vnd.github.diff' if diff else 'application/vnd.github+json','Content-Type':'application/json','User-Agent':'dynnav-orchestrator'})
        with self.opener.open(req,timeout=20) as r:
            raw=r.read(8*1024*1024+1)
            if len(raw)>8*1024*1024: raise ValueError('response exceeds limit')
            if 'rel="next"' in r.headers.get('Link',''): raise ValueError('pagination incomplete; refusing decision')
            return raw if diff else json.loads(raw)

    def inspect(self, number):
        n=int(number)
        if n<1: raise ValueError('invalid PR')
        pr=self.request(f'/pulls/{n}')
        sha=pr['head']['sha']
        diff=self.request(f'/pulls/{n}',diff=True)
        checks=self.request(f'/commits/{sha}/check-runs?per_page=100')
        statuses=self.request(f'/commits/{sha}/status?per_page=100')
        return pr,hashlib.sha256(diff).hexdigest(),checks,statuses

    def merge(self, number, receipt, enable=False):
        pr,digest,checks,statuses=self.inspect(number)
        protection=self.request('/branches/main/protection')
        reviews=self.request(f'/pulls/{int(number)}/reviews?per_page=100')
        reasons=eligibility(pr,digest,checks,statuses,protection,receipt,reviews)
        if enable and os.environ.get('DYNNAV_NON_BYPASS_CREDENTIAL_CONFIRMED')!='yes': reasons.append('non-bypass credential confirmation required')
        if reasons or not enable: return {'merged':False,'reasons':reasons or ['dry run; merge disabled']}
        # GitHub must independently enforce protections; use a non-bypass credential.
        merged=self.request(f'/pulls/{int(number)}/merge','PUT',{'sha':pr['head']['sha'],'merge_method':'merge'})
        if not merged.get('merged'): return merged
        head=self.request('/branches/main')['commit']['sha']
        comparison=self.request('/compare/'+merged['sha']+'...'+head)
        return merged|{'main_sha':head,'verified_on_main':comparison.get('status') in ('identical','ahead')}


def eligibility(pr,digest,checks,statuses,protection,receipt,review_records):
    reasons=[]
    if pr.get('state')!='open' or pr.get('draft') is not False or pr.get('mergeable_state')!='clean' or pr.get('mergeable') is not True: reasons.append('PR not clean and ready')
    if pr.get('base',{}).get('ref')!='main' or pr.get('base',{}).get('repo',{}).get('full_name')!=REPO or pr.get('head',{}).get('repo',{}).get('full_name')!=REPO: reasons.append('repository/base mismatch')
    sha=pr.get('head',{}).get('sha')
    if receipt.get('head')!=sha or receipt.get('diff_sha256')!=digest or receipt.get('number')!=pr.get('number') or receipt.get('reviewed') is not True: reasons.append('missing exact-head independent review receipt')
    # Deliberately conservative: require strict protected branch, reviews and nonempty required checks.
    required=protection.get('required_status_checks') or {}
    reviews=protection.get('required_pull_request_reviews') or {}
    if not protection.get('enforce_admins',{}).get('enabled') or required.get('strict') is not True or reviews.get('required_approving_review_count',0)<1: reasons.append('strict enforced protection/reviews not established')
    latest={}
    for r in sorted(review_records,key=lambda r:r.get('submitted_at') or ''):
        login=r.get('user',{}).get('login')
        if login and r.get('state') in ('APPROVED','CHANGES_REQUESTED','DISMISSED'): latest[login]=r
    approved=[r for login,r in latest.items() if login!=pr.get('user',{}).get('login') and r.get('state')=='APPROVED' and r.get('commit_id')==sha]
    if len(approved)<max(1,reviews.get('required_approving_review_count',0)) or any(r.get('state')=='CHANGES_REQUESTED' for r in latest.values()): reasons.append('exact-head independent approvals missing or changes requested')
    contexts={x:None for x in required.get('contexts',[])}
    for x in required.get('checks',[]): contexts[x['context']]=x.get('app_id')
    if not contexts: reasons.append('required check mapping absent')
    runs=checks.get('check_runs',[]); ss=statuses.get('statuses',[])
    if checks.get('total_count')!=len(runs) or statuses.get('total_count')!=len(ss): reasons.append('incomplete checks/statuses')
    for context,app_id in contexts.items():
        matched=[r.get('conclusion') if r.get('status')=='completed' and r.get('head_sha')==sha else 'pending' for r in runs if r.get('name')==context and (app_id in (None,-1) or r.get('app',{}).get('id')==app_id)]
        if app_id in (None,-1): matched += [r.get('state') for r in ss if r.get('context')==context]
        if matched!=['success']: reasons.append('required check not uniquely successful: '+context)
    if any(r.get('status')!='completed' or r.get('conclusion')!='success' for r in runs) or any(r.get('state')!='success' for r in ss): reasons.append('non-success check/status present')
    return reasons


def server(q,token,port=8765):
    if len(token)<32: raise ValueError('dashboard token must be at least 32 characters')
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup(); self.connection.settimeout(10)
        def log_message(self,*args): pass
        def reply(self,status,data):
            raw=json.dumps(data,indent=2).encode(); self.send_response(status)
            self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
        def authorized(self):
            if not hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+token): self.reply(401,{'error':'unauthorized'}); return False
            return True
        def do_GET(self):
            if self.path in ('/','/dashboard.js'):
                file=Path(__file__).with_name('dashboard.html' if self.path=='/' else 'dashboard.js'); raw=file.read_bytes()
                self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8' if self.path=='/' else 'text/javascript; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw); return
            if not self.authorized(): return
            if self.path!='/status': self.reply(404,{'error':'not found'}); return
            self.reply(200,q.snapshot())
        def do_POST(self):
            if not self.authorized(): return
            if self.path!='/control': self.reply(404,{'error':'not found'}); return
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096: raise ValueError('invalid body size')
                data=json.loads(self.rfile.read(n)); q.control(data['action'],data.get('id'),data.get('value')); self.reply(200,{'ok':True})
            except (ValueError,TypeError,KeyError): self.reply(400,{'error':'invalid control'})
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--db',default='state.sqlite'); sub=p.add_subparsers(dest='cmd',required=True)
    d=sub.add_parser('serve'); d.add_argument('--port',type=int,default=8765)
    sub.add_parser('discover')
    a=sub.add_parser('inspect'); a.add_argument('pr',type=int)
    m=sub.add_parser('merge'); m.add_argument('pr',type=int); m.add_argument('receipt',type=Path); m.add_argument('--enable',action='store_true')
    args=p.parse_args()
    if args.cmd=='serve': server(Queue(args.db),os.environ.get('DYNNAV_DASHBOARD_TOKEN',''),args.port).serve_forever(); return
    g=GitHub(os.environ.get('DYNNAV_GITHUB_TOKEN',''))
    if args.cmd=='discover':
        prs=g.request('/pulls?state=open&base=main&per_page=100'); result=[{'number':x['number'],'head':x['head']['sha'],'title':x['title'],'draft':x['draft']} for x in prs]
    elif args.cmd=='inspect':
        pr,digest,checks,statuses=g.inspect(args.pr); result={'number':pr['number'],'head':pr['head']['sha'],'diff_sha256':digest,'mergeable_state':pr.get('mergeable_state'),'checks':checks,'statuses':statuses}
    else:
        if args.enable and os.environ.get('DYNNAV_NON_BYPASS_CREDENTIAL_CONFIRMED')!='yes': raise ValueError('non-bypass credential confirmation required')
        result=g.merge(args.pr,json.loads(args.receipt.read_text()),args.enable)
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
