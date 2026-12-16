"""Prepare role-specific Codex job arguments; never invoke or authorize a model."""
import argparse
import json
from pathlib import Path
import re


def plan(agent, commit, task):
    if not re.fullmatch(r'[0-9a-f]{40}',commit) or not task.strip():
        raise ValueError('pinned source and nonempty task required')
    roles=json.loads(Path(__file__).with_name('roles.json').read_text())
    role=next((r for r in roles['agents'] if r['id']==agent),None)
    if role is None:
        raise ValueError('unknown agent')
    prompt=(f"DynNav Agent {agent}: {role['role']}\nBranch: {role['branch']}\nPinned source: {commit}\n"
            f"{roles['common_prompt']}\n{role['prompt']}\nAcceptance: {role['acceptance']}\n"
            "Work only in an isolated checkout. No network actions, credentials, pushes or merges. "
            "Return the actual test commands, results, patch summary and blockers.\n"
            f"Operator-assigned task:\n{task}")
    return {'agent':agent,'branch':role['branch'],'source_commit':commit,'argv':['codex','exec','--json','--sandbox','workspace-write',prompt],
            'execution_enabled':False,'reason':'Requires separately authorized runtime, sandbox and provider-enforced budget; this command only prepares a plan.'}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('agent');p.add_argument('commit');p.add_argument('task')
    a=p.parse_args()
    print(json.dumps(plan(a.agent,a.commit,a.task),indent=2))


if __name__=='__main__':
    main()
