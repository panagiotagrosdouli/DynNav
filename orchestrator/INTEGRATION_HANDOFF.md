# Coordinator handoff

Scope: separate orchestration runtime, not a change to the scientific algorithms, agent branches, existing task registry, web deployment or automations.

- Agent 12: review ownership boundaries, current protections, required checks and trusted reviewers. Approve a canonical scope mapping and registry ingestion protocol before connecting the scheduler to the production task registry. Review any live merge activation as separate privileged configuration.
- Agent 05: integrate the localhost API through an authenticated Research Studio backend; do not expose its bearer token or control API to a public frontend.
- Agent 07: independently review concurrency, credential isolation and process sandboxing, reproduce the tests on a full checkout, add adversarial and crash-recovery coverage before an untrusted/model execution adapter.
- Host operator: provide an authorized persistent Linux host and private storage if continuous execution is required. Set service resource limits, credential scopes, provider-enforced spending cap and actual usage accounting before any model calls. No purchase, deployment or new ChatGPT automation is authorized by this implementation.

Do not infer continuous AI execution from role registration, nor readiness from mocked merge tests. Preserve the existing automations and performance work.
