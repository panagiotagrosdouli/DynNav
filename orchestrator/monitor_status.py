"""Minimal versioned status for the private Studio monitor; no raw receipts."""
import json
import time


MAX_TASKS = 2000


def project_status(snapshot):
    agents = snapshot['agents']
    tasks = snapshot['tasks']
    if len(agents) != 12 or len(tasks) > MAX_TASKS:
        raise ValueError('Monitor snapshot exceeds supported bounds')
    projected = []
    for task in tasks:
        mission = None
        if task['kind'] == 'simulation_audit' and task['state'] == 'done':
            try:
                receipt = json.loads(task['result'])
                if (isinstance(receipt, dict) and receipt.get('integrity_status') == 'verified'
                        and type(receipt.get('reported_mission_passed')) is bool):
                    mission = receipt['reported_mission_passed']
            except (TypeError, ValueError):
                pass
        projected.append({
            'id': task['id'], 'agent': task['agent'], 'kind': task['kind'],
            'status': task['state'], 'attempts': task['attempts'],
            'heartbeat': task['heartbeat'], 'reported_mission_passed': mission,
        })
    return {
        'schema_version': 'dynnav-monitor-v1', 'observed_at': time.time(),
        'stopped': snapshot['stopped'],
        'agents': [{'id': a['id'], 'role': a['responsibility'], 'branch': a['branch'],
                    'paused': a['paused']} for a in agents],
        'tasks': projected,
        'quarantines': [{'task': q['task'], 'agent': q['agent'], 'at': q['at']}
                        for q in snapshot['quarantines']],
        'events': [{'seq': e['seq'], 'ts': e['at'], 'task': e['task'], 'event': e['event']}
                   for e in snapshot['events'][:100]],
        'actual_provider_cost_cents': None,
    }
