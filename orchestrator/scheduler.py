"""Local asyncio supervisor; subprocesses are isolated by attempt and process group."""
import asyncio
import json
import os
import signal
import sys
from pathlib import Path
from .core import Queue


async def execute(q,job,root,workspaces,timeout=45,lease=60):
    id,token=job['id'],job['token']
    # Preparation can fail before any process starts (e.g. stale path or disk error).
    # Record that attempt without crashing the supervisor or unrelated workers.
    try:
        workspace=Path(workspaces)/token
        workspace.mkdir(parents=True,mode=0o700,exist_ok=False)
        env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL','SYSTEMROOT') if k in os.environ}
        env['PYTHONPATH']=str(Path(__file__).resolve().parents[1])
        if job['kind']=='github' and 'DYNNAV_GITHUB_READ_TOKEN' in os.environ:
            env['DYNNAV_GITHUB_READ_TOKEN']=os.environ['DYNNAV_GITHUB_READ_TOKEN']
        body=json.dumps(dict(kind=job['kind'],root=str(Path(root).resolve()),payload=json.loads(job['payload']))).encode()
    except Exception as exc:
        q.finish(id,token,False,{'error':type(exc).__name__,'stage':'prepare'})
        return
    try:
        proc=await asyncio.create_subprocess_exec(sys.executable,'-m','orchestrator.worker',cwd=workspace,env=env,
              stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,start_new_session=True)
    except (Exception,asyncio.CancelledError) as exc:
        # No process handle returned: do not infer that no child exists.
        q.quarantine(id,token,'spawn '+type(exc).__name__)
        if isinstance(exc,asyncio.CancelledError):
            raise
        return
    io=asyncio.create_task(proc.communicate(body))
    end=asyncio.get_running_loop().time()+timeout
    try:
        while not io.done():
            await asyncio.wait({io},timeout=min(1,lease/4))
            if q.snapshot()['stopped'] or asyncio.get_running_loop().time()>=end or not q.heartbeat(id,token,lease,'worker running'):
                raise TimeoutError('stopped, timed out or lease lost')
        out,err=await io
        result=json.loads(out) if proc.returncode==0 else {'exit':proc.returncode,'error':'handler failed; inspect local configuration'}
        (workspace/'result.json').write_text(json.dumps(result,indent=2))
        q.finish(id,token,proc.returncode==0,result)
    except (Exception,asyncio.CancelledError) as exc:
        if proc.returncode is None:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
        await proc.wait()
        await asyncio.gather(io,return_exceptions=True)
        q.finish(id,token,False,{'error':type(exc).__name__})
        if isinstance(exc,asyncio.CancelledError):
            raise


async def run(q,root,workspaces,workers=2,once=False,interval=10,monitor_every=0):
    active=set()
    stopping=asyncio.Event()
    loop=asyncio.get_running_loop()
    for sig in (signal.SIGINT,signal.SIGTERM):
        loop.add_signal_handler(sig,stopping.set)
    try:
        while not stopping.is_set():
            for task in active:
                if task.done():
                    task.result()
            active={t for t in active if not t.done()}
            if monitor_every:
                q.schedule_monitor(monitor_every)
            while len(active)<workers:
                job=q.claim(workers=workers)
                if job is None:
                    break
                active.add(asyncio.create_task(execute(q,job,root,workspaces)))
            if once and not active:
                break
            if active:
                await asyncio.wait(active,timeout=1,return_when=asyncio.FIRST_COMPLETED)
            else:
                try:
                    await asyncio.wait_for(stopping.wait(),timeout=interval)
                except TimeoutError:
                    pass
    finally:
        for task in active:
            task.cancel()
        await asyncio.gather(*active,return_exceptions=True)
        for sig in (signal.SIGINT,signal.SIGTERM):
            loop.remove_signal_handler(sig)
