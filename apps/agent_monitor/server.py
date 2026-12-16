"""Private loopback dashboard for provisional Agent 12 dynnav-monitor-v1."""
import argparse
import base64
import binascii
from datetime import datetime, timezone
import hmac
import html
import json
import math
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request

LIMIT = 2_000_000
STATES = {"queued", "running", "blocked", "done", "failed"}
MAX_SNAPSHOT_AGE = 60


def valid_number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def render(snapshot):
    """Use recorded fields only; reject unknown schemas and never show raw results."""
    if not isinstance(snapshot, dict) or snapshot.get("schema_version") != "dynnav-monitor-v1":
        raise ValueError("unsupported schema version")
    observed = snapshot["observed_at"]
    now = time.time()
    if not valid_number(observed) or not -5 <= now - observed <= MAX_SNAPSHOT_AGE:
        raise ValueError("stale or invalid snapshot")
    agents, tasks, events, quarantines = (snapshot[k] for k in ("agents", "tasks", "events", "quarantines"))
    if not isinstance(quarantines, list) or len(quarantines) > 2000:
        raise ValueError("invalid quarantines")
    if not all(isinstance(v, list) for v in (agents, tasks, events)) or len(agents) != 12 or len(tasks) > 2000 or len(events) > 100:
        raise ValueError("unsupported snapshot size")
    ids = {a["id"] for a in agents}
    if ids != {f"{i:02}" for i in range(1,13)} or type(snapshot["stopped"]) is not bool:
        raise ValueError("unsupported agent registration")
    for a in agents:
        if type(a["paused"]) not in (int, bool) or a["paused"] not in (0,1) or not all(isinstance(a[k],str) for k in ("role","branch")):
            raise ValueError("invalid agent")
    if len({t["id"] for t in tasks}) != len(tasks):
        raise ValueError("duplicate task ID")
    for t in tasks:
        if t["agent"] not in ids or t["status"] not in STATES or type(t["attempts"]) is not int or t["attempts"]<0 or (t["heartbeat"] is not None and not valid_number(t["heartbeat"])):
            raise ValueError("invalid task")
    task_ids = {t["id"] for t in tasks}
    for q in quarantines:
        if q["agent"] not in ids or q["task"] not in task_ids or not valid_number(q["at"]):
            raise ValueError("invalid quarantine record")
    for t in tasks:
        mission = t["reported_mission_passed"]
        if mission is not None and (type(mission) is not bool or t["kind"] != "simulation_audit" or t["status"] != "done"):
            raise ValueError("invalid mission evidence")
    def esc(v): return html.escape(str(v),quote=True)
    def stamp(v): return datetime.fromtimestamp(v,timezone.utc).isoformat(timespec="seconds") if v is not None else "Not observed"
    def row(values): return "<tr>"+"".join("<td>"+esc(v)+"</td>" for v in values)+"</tr>"
    def table(title,heads,rows):
        return "<section><table><caption>"+esc(title)+"</caption><thead><tr>"+"".join("<th scope=\"col\">"+esc(h)+"</th>" for h in heads)+"</tr></thead><tbody>"+"".join(rows)+"</tbody></table></section>"
    roster=[]
    for a in sorted(agents,key=lambda a:a["id"]):
        own=[t for t in tasks if t["agent"]==a["id"]]
        active=[t for t in own if t["status"] == "running"]
        held=[q for q in quarantines if q["agent"] == a["id"]]
        if len(active)>1: raise ValueError("multiple active leases for one agent")
        last=max((t["heartbeat"] for t in own if t["heartbeat"] is not None),default=None)
        state=("quarantined (running lease)" if active else "quarantined") if held else (active[0]["status"] if active else ("paused" if a["paused"] else "no active task"))
        roster.append(row([a["id"],a["role"],a["branch"],state,active[0]["id"] if active else "—",stamp(last),len(own)]))
    history=[]
    for t in tasks:
        mission=t["reported_mission_passed"]
        safe="Not observed" if mission is None else ("Archived mission PASS" if mission else "Archived mission FAIL")
        history.append(row([t["id"],t["agent"],t["kind"],t["status"],t["attempts"],stamp(t["heartbeat"]),safe]))
    event_rows=[]
    for event in events:
        if not valid_number(event["ts"]): raise ValueError("invalid event time")
        event_rows.append(row([event["seq"],stamp(event["ts"]),event.get("task") or "—",event["event"]]))
    cents=snapshot.get("actual_provider_cost_cents")
    cost_text=f"Recorded provider cost: USD {cents/100:.2f}" if valid_number(cents) else "API usage/cost not reported"
    quarantine_rows=[row([q["agent"],q["task"],stamp(q["at"])]) for q in quarantines]
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DynNav Operator Monitor</title><style>body{font:15px system-ui;margin:clamp(1rem,3vw,2.5rem);color:#e9edf3;background:#080b10;line-height:1.55}h1{font-size:clamp(1.5rem,4vw,2rem)}section{overflow:auto;margin:1.5rem 0}table{border-collapse:collapse;width:100%;min-width:45rem}td,th{padding:.75rem;text-align:left;border-bottom:1px solid #334154;overflow-wrap:anywhere}caption{text-align:left;font-weight:bold;margin:.5rem 0;color:#5ee4d4}a{color:#5ee4d4}a:focus-visible{outline:2px solid #5ee4d4}p{max-width:85ch}</style></head><body><main><h1>DynNav operator monitor</h1>'
            '<p>Authenticated, read-only live retrieval of recorded queue state. Reload to refresh. Registered roles do not establish online AI agents. Assigned branches are configuration, not observed checkouts.</p><p>Global stop: '+esc(snapshot['stopped'])+' · '+esc(cost_text)+' · Snapshot UTC: '+esc(stamp(observed))+'</p><p>Model usage, GitHub commit/PR/CI, scientific validation, host resource use and total cost are not measured by this snapshot. No administrative writes are exposed here; use the authorized local runtime CLI.</p>'
            +table('Registered roles',['ID','Role','Assigned branch','Queue state','Active task','Last observed heartbeat (UTC)','Tasks'],roster)
            +table('Task records',['Task','Agent','Kind','Status','Attempts','Heartbeat (UTC)','Safe result summary'],history)
            +table('Quarantines',['Agent','Task','Recorded UTC'],quarantine_rows)
            +table('Recent queue events',['Sequence','Time (UTC)','Task','Event'],event_rows)+'</main></body></html>')


def fetch_snapshot(port, token):
    if type(port) is not int or not 1<=port<=65535 or len(token)<32: raise ValueError("invalid monitor configuration")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    req=urllib.request.Request(f"http://127.0.0.1:{port}/api/monitor-status",headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
    with opener.open(req,timeout=5) as response:
        data=response.read(LIMIT+1)
    if len(data)>LIMIT: raise ValueError("snapshot exceeds bound")
    return json.loads(data)


def handler(get_snapshot,password):
    if len(password)<32: raise ValueError("dashboard password must be at least 32 characters")
    expected=("operator:"+password).encode("utf-8")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,body,authenticate=False):
            data=body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            if authenticate: self.send_header("WWW-Authenticate",'Basic realm="DynNav local operator", charset="UTF-8"')
            self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}":
                return self.reply(403,"Forbidden host")
            auth=self.headers.get("Authorization","")
            try: supplied=base64.b64decode(auth[6:],validate=True) if auth.startswith("Basic ") else b""
            except (ValueError,binascii.Error): supplied=b""
            if not hmac.compare_digest(supplied,expected): return self.reply(401,"Authentication required",True)
            if self.path!="/": return self.reply(404,"Not found")
            try: body=render(get_snapshot())
            except (ValueError,KeyError,TypeError,OSError,OverflowError): return self.reply(503,"Runtime status unavailable or incompatible. No live state inferred.")
            return self.reply(200,body)
        def do_POST(self): return self.reply(405,"Read-only monitor")
    return Handler


def main():
    p=argparse.ArgumentParser(); p.add_argument("--port",type=int,default=8766); p.add_argument("--upstream-port",type=int,default=8765); a=p.parse_args()
    token=os.environ["DYNNAV_MONITOR_TOKEN"]; password=os.environ["DYNNAV_DASHBOARD_PASSWORD"]
    if len(token)<32 or hmac.compare_digest(token.encode(),password.encode()): raise ValueError("use separate monitor token and dashboard password")
    ThreadingHTTPServer(("127.0.0.1",a.port),handler(lambda:fetch_snapshot(a.upstream_port,token),password)).serve_forever()


if __name__=="__main__": main()
