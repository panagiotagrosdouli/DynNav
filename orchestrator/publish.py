"""Publish tested local checkpoints as draft PRs using a separate trusted token."""
import argparse
import base64
import json
import os
import re
import subprocess
from pathlib import Path
from runtime import Queue, SHA
from github_gate import GitHub, REPO


def publish(g,q,task_id,workspace_root):
    spec,result=q.begin_publication(task_id)
    progress={}
    try:
        workspace=Path(result['workspace']).resolve()
        if not workspace.is_relative_to(Path(workspace_root).resolve()): raise ValueError('workspace outside root')
        base,commit=spec['sha'],result['commit']; branch=result['branch']
        if not SHA.fullmatch(base) or not SHA.fullmatch(commit) or not re.fullmatch(r'runtime/agent-%02d/%s-[0-9a-f]{8}'%(spec['agent'],re.escape(task_id)),branch): raise ValueError('invalid checkpoint identity')
        env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0'}
        def git(*args): return subprocess.check_output(['git','--literal-pathspecs','-C',str(workspace),*args],env=env,timeout=20)
        if git('rev-parse',commit+'^').decode().strip()!=base or len(git('rev-list','--parents','-n','1',commit).split())!=2: raise ValueError('checkpoint must be single-parent directly on pinned source')
        tree=git('rev-parse',commit+'^{tree}').decode().strip()
        raw=git('diff','--no-ext-diff','--no-textconv','--name-status','--no-renames','-z',base,commit).decode().split('\0')[:-1]
        if not raw or len(raw)%2 or len(raw)>100: raise ValueError('empty or oversized change set')
        changes=[]
        for status,path in zip(raw[::2],raw[1::2]):
            if status not in ('A','M','D') or Path(path).is_absolute() or any(x in ('.','..','.git') for x in path.split('/')) or any(ord(x)<32 for x in path) or not any(path==a or path.startswith(a.rstrip('/')+'/') for a in spec['paths']): raise ValueError('unexpected path or change type')
            entry=git('ls-tree','-z',base if status=='D' else commit,'--',path).decode().rstrip('\0')
            meta,name=entry.split('\t',1); mode,kind,blob=meta.split()
            if name!=path or mode not in ('100644','100755') or kind!='blob': raise ValueError('only regular files supported')
            item={'path':path,'mode':mode,'type':'blob','sha':None}
            if status!='D':
                payload=git('cat-file','blob',blob)
                if len(payload)>1_000_000: raise ValueError('blob size limit')
                remote=g.call('/git/blobs','POST',{'content':base64.b64encode(payload).decode(),'encoding':'base64'})
                if remote['sha']!=blob: raise ValueError('blob identity mismatch')
                item['sha']=blob
            changes.append(item)
        base_tree=g.call('/git/commits/'+base)['tree']['sha']
        remote_tree=g.call('/git/trees','POST',{'base_tree':base_tree,'tree':changes})['sha']
        if remote_tree!=tree: raise ValueError('complete tree identity mismatch')
        remote_commit=g.call('/git/commits','POST',{'message':'DynNav runtime checkpoint '+task_id,'tree':tree,'parents':[base]})['sha']; progress['commit']=remote_commit
        if q.snapshot()['control'][0]['stopped']: raise RuntimeError('emergency stop before branch publication')
        g.call('/git/refs','POST',{'ref':'refs/heads/'+branch,'sha':remote_commit}); progress['branch']=branch
        if q.snapshot()['control'][0]['stopped']: raise RuntimeError('emergency stop before PR publication')
        pr=g.call('/pulls','POST',{'title':'DynNav Agent %02d: %s'%(spec['agent'],task_id),'head':branch,'base':'main','draft':True,'body':'Pinned source: '+base+'\nLocal tested commit: '+commit+'\nExact tree: '+tree+'\nIndependent review and exact-head CI required. No scientific or physical validation inferred.'})
        progress.update(pr=pr['number'],url=pr['html_url']); q.end_publication(task_id,'published',progress); return progress
    except Exception as e:
        q.end_publication(task_id,'recovery',dict(progress,error=type(e).__name__)); raise

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--db',type=Path,required=True); p.add_argument('--workspaces',type=Path,required=True); p.add_argument('--task',required=True); p.add_argument('--apply',action='store_true'); a=p.parse_args()
    if not a.apply: p.error('explicit publisher activation required')
    if not a.db.is_file(): p.error('existing runtime database required')
    print(json.dumps(publish(GitHub(os.environ.get('DYNNAV_GITHUB_TOKEN')),Queue(a.db),a.task,a.workspaces),indent=2))
