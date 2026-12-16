"""Bounded read-only GitHub adapter; never merges or mutates remote state."""
import argparse
import hashlib
import json
import os
import time
import urllib.error
import urllib.request

REPO='panagiotagrosdouli/DynNav'
BASE='https://api.github.com/repos/'+REPO

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class GitHub:
    def __init__(self, token=None, requests=12):
        if not 1<=requests<=30: raise ValueError('request limit must be 1..30')
        self.token=token; self.remaining=requests; self.last=0
        self.opener=urllib.request.build_opener(NoRedirect())
    def get(self,path,accept='application/vnd.github+json'):
        if not path.startswith('/') or path.startswith('//') or '..' in path: raise ValueError('invalid path')
        if not self.remaining: raise RuntimeError('request budget exhausted')
        time.sleep(max(0,1-(time.monotonic()-self.last)))
        self.remaining-=1; self.last=time.monotonic()
        headers={'Accept':accept,'User-Agent':'DynNav-read-only','X-GitHub-Api-Version':'2022-11-28'}
        if self.token: headers['Authorization']='Bearer '+self.token
        with self.opener.open(urllib.request.Request(BASE+path,headers=headers),timeout=15) as response:
            data=response.read(5_000_001)
            if len(data)>5_000_000: raise RuntimeError('response exceeds bound')
            if response.headers.get('X-RateLimit-Remaining')=='0': self.remaining=0
        return data
    def obj(self,path): return json.loads(self.get(path))
    def inspect(self,number):
        if type(number) is not int or number<1: raise ValueError('invalid PR')
        p=self.obj('/pulls/'+str(number)); sha=p['head']['sha']
        if len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha): raise ValueError('invalid SHA')
        diff=self.get('/pulls/'+str(number),'application/vnd.github.diff')
        checks=self.obj('/commits/'+sha+'/check-runs?per_page=100')
        status=self.obj('/commits/'+sha+'/status?per_page=100')
        final=self.obj('/pulls/'+str(number))
        return {'number':number,'head':sha,'base':p['base']['sha'],'diff_sha256':hashlib.sha256(diff).hexdigest(),'diff_bytes':len(diff),'head_stable':final['head']['sha']==sha and final['base']['sha']==p['base']['sha'],'checks':checks,'combined_status':status,'merge_authorized':False,'reason':'No independently reviewed diff, effective protection policy or merge authority established by this adapter.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--pr',type=int); a=p.parse_args(); g=GitHub(os.getenv('DYNNAV_GITHUB_READ_TOKEN'))
    print(json.dumps(g.inspect(a.pr) if a.pr else g.obj('/pulls?state=open&per_page=30'),indent=2))
