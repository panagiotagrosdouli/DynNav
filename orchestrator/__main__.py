import argparse
import asyncio
import json
from pathlib import Path
from .core import Queue
from .scheduler import run


def main():
    p=argparse.ArgumentParser(description='DynNav local orchestrator')
    p.add_argument('--db',default=str(Path.home()/'.local/state/dynnav/queue.sqlite3'))
    sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('add')
    a.add_argument('id'); a.add_argument('agent'); a.add_argument('kind',choices=['audit','github'])
    a.add_argument('--resource',required=True); a.add_argument('--paths',nargs='*',default=[])
    a.add_argument('--priority',type=int,default=10); a.add_argument('--depends',nargs='*',default=[])
    a=sub.add_parser('run'); a.add_argument('--root',default='.'); a.add_argument('--workers',type=int,choices=range(1,13),default=2); a.add_argument('--once',action='store_true'); a.add_argument('--monitor-every',type=int,default=0)
    a=sub.add_parser('control'); a.add_argument('action',choices=['stop','resume-all','pause','resume','priority','restart']); a.add_argument('--agent'); a.add_argument('--task'); a.add_argument('--priority',type=int)
    a=sub.add_parser('recover'); a.add_argument('id'); a.add_argument('--worker-confirmed-stopped',action='store_true')
    sub.add_parser('status'); a=sub.add_parser('dashboard'); a.add_argument('--port',type=int,default=8765)
    args=p.parse_args(); db=Path(args.db); db.parent.mkdir(parents=True,exist_ok=True,mode=0o700); q=Queue(db)
    if args.command=='add': q.add(args.id,args.agent,args.kind,{'paths':args.paths},args.resource,priority=args.priority,deps=args.depends)
    elif args.command=='run': asyncio.run(run(q,args.root,db.parent/'attempts',args.workers,args.once,monitor_every=args.monitor_every))
    elif args.command=='control': q.control(args.action,args.agent,args.task,args.priority)
    elif args.command=='recover': print(q.recover(args.id,worker_confirmed_stopped=args.worker_confirmed_stopped))
    elif args.command=='dashboard':
        from .dashboard import serve
        serve(q,args.port)
    else: print(json.dumps(q.snapshot(),indent=2))


if __name__=='__main__': main()
