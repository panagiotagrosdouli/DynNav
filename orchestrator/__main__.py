"""Operator CLI: durable local queue, bounded service and guarded GitHub inspection."""
import argparse
import concurrent.futures
import json
import os
import signal
import threading
from pathlib import Path
from .config import ROLES
from .queue import Queue
from .worker import run_one
from .dashboard import server
from .github import GitHub,merge_if_eligible,monitor_once,controller_lock


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='state/orchestrator.sqlite3');p.add_argument('--workers',type=int,default=2);p.add_argument('--daily-cents',type=int,default=0);p.add_argument('--monthly-cents',type=int,default=0);p.add_argument('--agent-budgets',type=Path)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('roles');sub.add_parser('status')
    submit=sub.add_parser('submit');submit.add_argument('task',type=Path)
    run=sub.add_parser('run');run.add_argument('--root',required=True,type=Path);run.add_argument('--workspace',required=True,type=Path);run.add_argument('--once',action='store_true')
    dashboard=sub.add_parser('dashboard');dashboard.add_argument('--port',type=int,default=8765)
    ctl=sub.add_parser('control');ctl.add_argument('action');ctl.add_argument('target',nargs='?');ctl.add_argument('--value',type=int)
    sub.add_parser('github-discover')
    inspect=sub.add_parser('github-inspect');inspect.add_argument('number',type=int)
    monitor=sub.add_parser('github-monitor');monitor.add_argument('--receipts',type=Path,required=True);monitor.add_argument('--required',nargs='+',required=True);monitor.add_argument('--authorize-merge',action='store_true');monitor.add_argument('--once',action='store_true');monitor.add_argument('--interval',type=int,default=300)
    review=sub.add_parser('github-review');review.add_argument('number',type=int);review.add_argument('receipt',type=Path);review.add_argument('--required',nargs='+',required=True);review.add_argument('--authorize-merge',action='store_true')
    args=p.parse_args()
    def queue(): return Queue(args.db,workers=args.workers,daily_cents=args.daily_cents,monthly_cents=args.monthly_cents,agent_budgets=json.loads(args.agent_budgets.read_text()) if args.agent_budgets else None)
    if args.command=='roles': return print(json.dumps([vars(r)|{'prompt':r.prompt} for r in ROLES.values()],indent=2))
    if args.command in ('github-discover','github-inspect','github-review','github-monitor'):
        live=getattr(args,'authorize_merge',False)
        # Merge credentials are deliberately separate from read-only discovery and workers.
        if live and os.environ.get('DYNNAV_NON_BYPASS_MERGE_IDENTITY')!='confirmed': p.error('Non-bypass merge identity not attested')
        client=GitHub(os.environ.get('DYNNAV_MERGE_TOKEN' if live else 'DYNNAV_GITHUB_READ_TOKEN'))
        with controller_lock(args.db):
            if args.command=='github-monitor':
                if args.interval<60: p.error('Minimum monitoring interval is 60 seconds')
                import time
                import urllib.error
                q=queue()
                while True:
                    delay=args.interval
                    try: monitor_once(client,q,args.receipts,args.required,authorized=live)
                    except urllib.error.HTTPError as e:
                        if args.once or e.code not in (403,429,502,503,504): raise
                        for raw in (e.headers.get('Retry-After',''),e.headers.get('X-RateLimit-Reset','')):
                            if raw.isdigit():
                                seconds=int(raw);seconds=seconds-time.time() if seconds>1000000000 else seconds
                                delay=max(delay,seconds+1)
                        if delay>86400: raise
                        q.observe('github_monitor_error',{'http_status':e.code,'retry_after_seconds':round(delay)})
                    if args.once: return
                    time.sleep(delay)
            if args.command=='github-discover': result=[{'number':r['number'],'head':r['head']['sha'],'branch':r['head']['ref'],'draft':r['draft']} for r in client.discover()]
            elif args.command=='github-inspect': result=client.inspect(args.number)
            else: result=merge_if_eligible(client,args.number,json.loads(args.receipt.read_text()),args.required,authorized=live,stop=queue().is_stopped)
        return print(json.dumps(result,indent=2))
    q=queue()
    if args.command=='status': return print(json.dumps(q.snapshot(),indent=2))
    if args.command=='submit':
        task=json.loads(args.task.read_text()); return print(json.dumps({'submitted':q.submit(**task)}))
    if args.command=='control': return q.control(args.action,args.target,args.value)
    if args.command=='dashboard': return server(q,os.environ.get('DYNNAV_OPERATOR_TOKEN'),args.port,monitor_token=os.environ.get('DYNNAV_MONITOR_TOKEN')).serve_forever()
    if args.command=='run':
        if any(os.environ.get(k) for k in ('DYNNAV_MERGE_TOKEN','DYNNAV_GITHUB_READ_TOKEN','DYNNAV_OPERATOR_TOKEN','DYNNAV_MONITOR_TOKEN','OPENAI_API_KEY','GH_TOKEN','GITHUB_TOKEN')): p.error('Worker environment must not contain external write/API credentials')
        stop=threading.Event()
        for sig in (signal.SIGINT,signal.SIGTERM): signal.signal(sig,lambda *a:stop.set())
        def loop(index):
            while not stop.is_set():
                worked=run_one(q,f'{os.getpid()}:{index}',args.root,args.workspace,stop.is_set)
                if not worked and args.once: return
                if not worked: stop.wait(2)
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(loop,i) for i in range(args.workers)]
            done,_=concurrent.futures.wait(futures,return_when=concurrent.futures.FIRST_EXCEPTION)
            if any(f.exception() for f in done): stop.set()
            for f in futures: f.result()

if __name__=='__main__': main()
