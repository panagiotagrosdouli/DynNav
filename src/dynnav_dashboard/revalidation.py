"""Join historical evidence, declared source contracts and revision-bound reruns.

No API calls on dashboard render. A snapshot is not a live result or evidence
that a particular research algorithm passed.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from .recorded_programme import ROOT, load_recorded_programme

REQUEST = "configs/contributions/full_recorded_validation.json"
GATE = "configs/contributions/real_data_gate.json"
LEDGER = "docs/audits/REAL_DATA_REPLAY_2026-12-15.json"
SNAPSHOT = "docs/audits/REAL_DATA_RERUN_SNAPSHOT_2026-12-16.json"
EXPECTED = [f"C{i:02d}" for i in range(28)]


def read_json(path):
    """Read a JSON file."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"non-standard JSON constant: {value}")

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=reject_constant)


def safe_path(root, value):
    """Resolve a path and refuse one outside ``root``."""
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("unsafe repository path")
    path = PurePosixPath(value)
    target = (root / path).resolve()
    if path.is_absolute() or ".." in path.parts or not target.is_relative_to(root.resolve()):
        raise ValueError("unsafe repository path")
    return target


def keyed_tracks(rows):
    """Index the tracks by their identifier."""
    if not isinstance(rows, list) or [row["id"] for row in rows] != EXPECTED:
        raise ValueError("expected ordered C00–C27 tracks")
    return {row["id"]: row for row in rows}


def load_revalidation(root=ROOT, *, verify_workflow_files=False):
    """Read and check the revalidation records."""
    root = Path(root)
    request = read_json(root / REQUEST)
    gate = read_json(root / GATE)
    # Strict parsing of the manifests only; legacy scientific reports can use
    # historical encodings and must not be silently rewritten here.
    read_json(root / LEDGER)
    history = load_recorded_programme(root / LEDGER, root=root)
    snapshot = read_json(root / SNAPSHOT)
    requests = keyed_tracks(request["expected_tracks"])
    contracts = keyed_tracks(gate["tracks"])
    historical = keyed_tracks(history["tracks"])
    if request["physical_dynnav_trials"] != 0:
        raise ValueError("unexpected physical trial claim")
    if snapshot["request"] != request["request"] or snapshot["repository"] != "panagiotagrosdouli/DynNav":
        raise ValueError("snapshot belongs to another request")
    if not re.fullmatch(r"[a-f0-9]{40}", snapshot["head_sha"]):
        raise ValueError("snapshot must identify an exact revision")
    workflows = {row["workflow"] for row in requests.values()}
    if len(workflows) != request["expected_distinct_workflows"]:
        raise ValueError("distinct workflow count mismatch")
    runs = {}
    seen_ids = set()
    for run in snapshot["runs"]:
        workflow, rid = run["workflow"], run["run_id"]
        if workflow in runs or type(rid) is not int or rid <= 0 or rid in seen_ids:
            raise ValueError("duplicate or invalid workflow receipt")
        status, conclusion = run["status"], run["conclusion"]
        if status not in {"queued", "in_progress", "requested", "waiting", "pending", "completed"}:
            raise ValueError("unknown workflow status")
        if (status == "completed") != (conclusion is not None):
            raise ValueError("workflow status and conclusion disagree")
        if conclusion not in {
            None,
            "success",
            "failure",
            "cancelled",
            "skipped",
            "timed_out",
            "action_required",
            "neutral",
            "stale",
            "startup_failure",
        }:
            raise ValueError("unknown workflow conclusion")
        runs[workflow] = run
        seen_ids.add(rid)
    if set(runs) != workflows:
        raise ValueError("snapshot does not cover every requested workflow")
    for workflow in workflows:
        if not re.fullmatch(r"\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml", workflow):
            raise ValueError("invalid workflow path")
        if verify_workflow_files and REQUEST not in safe_path(root, workflow).read_text(encoding="utf-8"):
            raise ValueError(f"missing replay trigger: {workflow}")
    rows = []
    for track in EXPECTED:
        req, contract, retained = requests[track], contracts[track], historical[track]
        if req["status"] != "requested_not_verified":
            raise ValueError(f"{track}: request must not claim execution")
        if retained["retained_report"] != contract["retained_report"]:
            raise ValueError(f"{track}: conflicting retained report paths")
        for record in (contract, retained):
            if record["full_real_world_validation"] is not False or record["physical_dynnav_trials"] != 0:
                raise ValueError(f"{track}: unsupported physical validation claim")
        source = urlparse(contract["official_source"])
        if source.scheme != "https" or not source.netloc or source.username or source.password:
            raise ValueError(f"{track}: invalid declared source URL")
        report_path = safe_path(root, retained["retained_report"])
        run = runs[req["workflow"]]
        rows.append(
            dict(
                id=track,
                dataset=retained["dataset"],
                declared_source=contract["official_source"],
                historical_run_id=retained["run_id"],
                historical_execution=retained["execution"],
                historical_scope=retained["scope"],
                evidence_class=contract["evidence_class"],
                remaining_gate=retained["remaining_gate"],
                retained_report=retained["retained_report"],
                retained_report_sha256=hashlib.sha256(report_path.read_bytes()).hexdigest(),
                historical_archive_reviewed=retained["archive_independently_reviewed_for_this_run"],
                workflow=req["workflow"],
                rerun_id=run["run_id"],
                rerun_status=run["status"],
                rerun_conclusion=run["conclusion"],
                full_real_world_validation=False,
                physical_dynnav_trials=0,
            )
        )
    return dict(
        request=request["request"],
        observed_date=snapshot["observed_date"],
        head_sha=snapshot["head_sha"],
        pull_request=snapshot["pull_request"],
        scope=snapshot["scope"],
        workflow_count=len(runs),
        tracks=rows,
    )
