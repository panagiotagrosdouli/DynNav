"""Versioned role configurations; branch names are namespaces, not claims of activity."""
from orchestrator.runtime import ROLES, PROMPT

ACCEPTANCE = [
    'Exact assumptions, proofs or counterexamples, analytic and numerical checks.',
    'Disjoint data splits, matched baselines, retained negative findings.',
    'Build, interface tests, separate simulated and physical validation.',
    'Pinned source audit, accurate claim boundaries, valid references.',
    'Authenticated controls, tested frontend and no unauthorized deployment.',
    'Dataset license, hashes, split integrity, executed statistical analysis.',
    'Regression and negative controls, defensive security only.',
    'Verified literature, reproducible numbers, scoped novelty.',
    'CAD/EDA checks and no actuation without physical authorization.',
    'Matched workloads, warm/cold timing, accuracy and safety preservation.',
    'Reproducible simulation, seeds, environment and failure records.',
    'Independent exact-head review, required checks and protected merge authority.',
]

def configuration():
    return {f'{i:02}': {'role': role, 'system_prompt': f'Agent {i:02} — {role}. {PROMPT} Acceptance: {ACCEPTANCE[i-1]}',
        'branch_prefix': f'ultimate/runtime-agent-{i:02}/', 'workspace_prefix': f'agent-{i:02}/', 'acceptance': ACCEPTANCE[i-1],
        'max_active_tasks': 1, 'daily_paid_microusd': 0, 'monthly_paid_microusd': 0, 'timeout_seconds': 600,
        'recovery': 'lease, fenced completion, quarantine expired work; confirm dead before recovery'} for i,role in enumerate(ROLES,1)}

if __name__=='__main__':
    import json
    print(json.dumps(configuration(),indent=2))
