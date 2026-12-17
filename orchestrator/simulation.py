"""Fixed, zero-cost Agent 11 evidence adapter for the shared queue."""
import sys

from tools import agent11_orchestrator_worker as audit


def validate_binding(task_id, agent, resource, cost_cents, payload):
    audit.validate_task(payload)
    if (agent != "11" or type(cost_cents) is not int or cost_cents != 0
            or task_id != payload["task_id"]
            or resource != "simulation-archive:" + payload["archive_sha256"]):
        raise ValueError("Invalid Agent 11 task binding")


def simulation_audit(task, root, payload):
    if sys.version_info < (3, 11):
        raise ValueError("Simulation evidence audit requires Python 3.11+")
    validate_binding(task["id"], task["agent"], task["resource"],
                     task["cost_cents"], payload)
    receipt = audit.inspect(payload, root)
    if receipt["integrity_status"] != "verified":
        raise ValueError("Unverified simulation evidence")
    return receipt
