"""Bounded local handlers and supervised processes. No implicit network or Git writes."""
import hashlib
import json
import multiprocessing as mp
import os
import re
import signal
import stat
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from .config import ROLES


ARCHIVE_SIZE_LIMIT = 512 * 1024 * 1024


def contained(root, path):
    p = (Path(root) / path).resolve()
    if not p.is_relative_to(Path(root).resolve()):
        raise ValueError("Path outside approved root")
    return p


def digest(stream, *, max_bytes=None, copy_to=None):
    """Hash a bounded read, optionally writing the very same bytes to a snapshot."""
    h=hashlib.sha256()
    total=0
    for block in iter(lambda: stream.read(1024*1024),b''):
        total+=len(block)
        if max_bytes is not None and total>max_bytes:
            raise ValueError("Archive exceeds local resource cap")
        if copy_to is not None and copy_to.write(block)!=len(block):
            raise OSError("Incomplete archive snapshot write")
        h.update(block)
    return h.hexdigest()


def archive_audit(root,payload,workspace=None):
    path=contained(root,payload['path'])
    flags=os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
    # A private temporary file binds the pinned digest and every ZIP member to
    # identical bytes, even if a concurrent publisher changes and restores the
    # open source inode between digest checks. No member is ever extracted.
    with os.fdopen(os.open(path,flags),'rb',buffering=0) as source:
        info=os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>ARCHIVE_SIZE_LIMIT:
            raise ValueError("Invalid archive type or size")
        with tempfile.TemporaryFile(dir=workspace) as archive:
            actual=digest(source,max_bytes=ARCHIVE_SIZE_LIMIT,copy_to=archive)
            if actual!=payload['sha256']: raise ValueError("Archive SHA-256 mismatch")
            archive.seek(0)
            with zipfile.ZipFile(archive) as z:
                infos=z.infolist()
                if len(infos)>10000 or sum(i.file_size for i in infos)>ARCHIVE_SIZE_LIMIT:
                    raise ValueError("Archive exceeds local resource cap")
                if len({i.filename for i in infos})!=len(infos): raise ValueError("Duplicate ZIP members")
                files={}
                for i in infos:
                    if not i.is_dir():
                        with z.open(i) as f: files[i.filename]=digest(f)  # CRC checked by complete read
        # Preserve the source-change rejection, but inventory only the private
        # snapshot. Bound this reread too, in case the source has grown.
        source.seek(0)
        if digest(source,max_bytes=ARCHIVE_SIZE_LIMIT)!=actual: raise ValueError("Archive changed during audit")
    return {'sha256':actual,'members':files,'validation':'retained archive integrity; no new experiment'}


def git_audit(root,payload):
    path=contained(root,payload['path'])
    sha=payload['sha']
    if not re.fullmatch('[a-f0-9]{40}',sha): raise ValueError("Expected full pinned SHA")
    env={'PATH':os.defpath,'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull,'GIT_TERMINAL_PROMPT':'0'}
    def git(*args):
        return subprocess.check_output(['git','-C',str(path),'-c','core.fsmonitor=false',*args],env=env,timeout=20,text=True).strip()
    if git('rev-parse','HEAD')!=sha: raise ValueError("Checkout revision mismatch")
    return {'sha':sha,'clean':not bool(git('status','--porcelain')),'validation':'source identity only'}


def codex_command(agent, task):
    return ['codex','exec','--sandbox','workspace-write','--ask-for-approval','never','--ignore-user-config','--ephemeral','--json',ROLES[agent].prompt+'\nDo not commit or push. Run relevant tests and retain failures. Operator-approved task: '+task]


def codex_audit(task,root,workspace,data):
    # Explicit, externally verified included-only allowance. No API billing key.
    if os.environ.get('DYNNAV_CODEX_EXECUTION')!='approved-included-only' or os.environ.get('DYNNAV_CODEX_BUDGET_ATTESTATION')!='verified-zero-incremental-spend' or os.environ.get('DYNNAV_CODEX_ISOLATION')!='verified-dedicated-host':
        raise ValueError("Codex execution disabled: provision isolated executor and verified provider budget")
    if task['cost_cents']!=0 or os.environ.get('OPENAI_API_KEY') or not shutil.which('codex'):
        raise ValueError('Codex unavailable or paid execution not authorized')
    home=os.environ.get('DYNNAV_CODEX_HOME')
    if not home or not Path(home).is_dir(): raise ValueError('Dedicated authenticated CODEX_HOME required')
    if not isinstance(data.get('instruction'),str) or not 1<=len(data['instruction'])<=10000: raise ValueError('Invalid approved instruction')
    sha=data['sha'];source=contained(root,data['path']);repo=Path(workspace)/'checkout'
    if not re.fullmatch('[a-f0-9]{40}',sha): raise ValueError('Expected full pinned SHA')
    scopes=data['paths']
    if not isinstance(scopes,list) or not scopes or any(not isinstance(p,str) or not p or Path(p).is_absolute() or '..' in Path(p).parts or p.startswith(('.git','/')) for p in scopes): raise ValueError('Explicit safe write scopes required')
    isolated_home=Path(workspace)/'home';isolated_home.mkdir()
    env={'PATH':os.environ.get('PATH',os.defpath),'HOME':str(isolated_home),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull,'GIT_TERMINAL_PROMPT':'0','GIT_TEMPLATE_DIR':str(isolated_home),'CODEX_HOME':str(Path(home).resolve()),'LANG':'C.UTF-8'}
    def git(cwd,*args):
        return subprocess.check_output(['git','-C',str(cwd),'-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false',*args],env=env,timeout=min(60,task['timeout']))
    origin=git(source,'remote','get-url','origin').decode().strip()
    if origin not in ('https://github.com/panagiotagrosdouli/DynNav','https://github.com/panagiotagrosdouli/DynNav.git','git@github.com:panagiotagrosdouli/DynNav.git'): raise ValueError('Unexpected source origin')
    git(source,'clone','--local','--no-hardlinks','--no-checkout','--no-tags',str(source),str(repo))
    git(repo,'remote','remove','origin');git(repo,'checkout','--detach',sha)
    git(repo,'checkout','-B',ROLES[task['agent']].branch)
    cfg=(repo/'.git/config').read_bytes()
    with (Path(workspace)/'codex.jsonl').open('wb') as stdout,(Path(workspace)/'codex.stderr').open('wb') as stderr:
        cmd=codex_command(task['agent'],data['instruction']);cmd[0]=shutil.which('codex')
        completed=subprocess.run(cmd,cwd=repo,env=env,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,timeout=task['timeout'],check=False)
    if completed.returncode!=0: raise ValueError('Codex nonzero exit; inspect restricted local logs')
    if git(repo,'rev-parse','HEAD').decode().strip()!=sha or git(repo,'remote').strip() or (repo/'.git/config').read_bytes()!=cfg: raise ValueError('Agent changed Git control state')
    changed=set(git(repo,'diff','--name-only','-z','HEAD').decode().strip('\0').split('\0'))|set(git(repo,'ls-files','--others','--exclude-standard','-z').decode().strip('\0').split('\0'))
    changed.discard('')
    if any(not any(p==s.rstrip('/') or p.startswith(s.rstrip('/')+'/') for s in scopes) or (repo/p).is_symlink() or not (repo/p).resolve().is_relative_to(repo.resolve()) for p in changed): raise ValueError('Agent changed unauthorized paths')
    git(repo,'diff','--check','HEAD')
    if changed: git(repo,'add','--',*sorted(changed))
    git(repo,'diff','--cached','--check','HEAD')
    patch=git(repo,'diff','--cached','--binary','HEAD');(Path(workspace)/'candidate.patch').write_bytes(patch)
    usage=None;complete=False
    with (Path(workspace)/'codex.jsonl').open() as events:
        for line in events:
            event=json.loads(line)
            if event.get('type')=='turn.completed': complete=True;usage=event.get('usage')
    if not complete: raise ValueError('No completed Codex turn receipt')
    return {'source_sha':sha,'branch':ROLES[task['agent']].branch,'changed_paths':sorted(changed),'patch_sha256':hashlib.sha256(patch).hexdigest(),'usage':usage,'validation':'candidate patch only; independent test/review and push required','actual_provider_cost_cents':None}


def execute(task,root,workspace):
    data=json.loads(task['payload'])
    if task['kind']=='archive': return archive_audit(root,data,workspace)
    if task['kind']=='git_audit': return git_audit(root,data)
    if task['kind']=='simulation_audit':
        from .simulation import simulation_audit
        return simulation_audit(task, root, data)
    if task['kind']=='codex': return codex_audit(task,root,workspace,data)
    raise ValueError('Unknown task kind')


def child(task,root,workspace,pipe):
    if os.name=='posix': os.setsid()
    try:
        if os.name=='posix':
            import resource
            resource.setrlimit(resource.RLIMIT_CPU,(task['timeout']+5,task['timeout']+5))
            # Only the archive handler writes a private, byte-counted snapshot.
            # Permit its existing 512 MiB input cap; other task kinds retain
            # their 256 MiB file limit.
            file_limit=ARCHIVE_SIZE_LIMIT if task['kind']=='archive' else 256*1024*1024
            resource.setrlimit(resource.RLIMIT_FSIZE,(file_limit,file_limit))
        pipe.send((True,execute(task,root,workspace)))
    except Exception as exc:
        pipe.send((False,{'error':type(exc).__name__+': '+str(exc)[:500]}))
    finally: pipe.close()


def stop_process(p):
    if p.is_alive():
        if os.name=='posix':
            try:
                if os.getpgid(p.pid)==p.pid: os.killpg(p.pid,signal.SIGKILL)
                else: p.kill()
            except ProcessLookupError: pass
        else: p.kill()
    p.join(5)
    if p.is_alive(): raise RuntimeError("Worker could not be terminated")


def run_one(queue,worker,root,workspace_root,stop=lambda:False):
    task=queue.claim(worker)
    if not task: return False
    ident,token=task['id'],task['token']
    workspace=Path(workspace_root)/task['agent']/token
    try: workspace.mkdir(parents=True,exist_ok=False)
    except OSError:
        queue.finish(ident,token,False,{'error':'Workspace creation failed'});return True
    ctx=mp.get_context('spawn')
    receiver,sender=ctx.Pipe(duplex=False)
    p=ctx.Process(target=child,args=(task,str(root),str(workspace),sender))
    ok,result=False,{'error':'worker exited without result'}
    started=time.monotonic()
    try:
        p.start(); sender.close()
        while True:
            if stop() or time.monotonic()-started>task['timeout'] or not queue.heartbeat(ident,token,checkpoint='executing'):
                result={'error':'cancelled, timed out or lease lost'}; break
            if receiver.poll(.25):
                try: ok,result=receiver.recv()
                except EOFError: pass
                break
            if not p.is_alive(): break
    finally:
        sender.close(); receiver.close()
        if p.pid is not None: stop_process(p)
    # Only the current, unexpired lease may publish a result; per-attempt workspace is unique.
    result['wall_seconds']=round(time.monotonic()-started,6)
    state=queue.finish(ident,token,ok,result,return_state=True)
    if state is not None:
        tmp=workspace/'receipt.tmp';tmp.write_text(json.dumps({'worker_ok':state=='done','worker_reported_ok':ok,'task_state':state,'result':result},indent=2,allow_nan=False));tmp.replace(workspace/'receipt.json')
    return True
