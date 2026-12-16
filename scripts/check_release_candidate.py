"""Read-only release-candidate CI gate; never tags, publishes or deploys."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

REPO = "panagiotagrosdouli/DynNav"
API = "https://api.github.com"
# Job names are exact GitHub Actions display names, including matrix arms.
REQUIRED = {
    "ci.yml": {"Python 3.10", "Python 3.11", "Python 3.12", "ROS 2 Jazzy / Nav2 plugin",
               "Website build", "Researcher web build", "Vercel grid demo build and planner tests",
               "Markdown inventory and local links"},
    "paper-build.yml": {"latex"},
    "repository-quality.yml": {"quality"},
    "web-portal.yml": {"Build web interfaces"},
    "researcher-runtime.yml": {"browser", "dashboard"},
    "streamlit-dashboard.yml": {"dashboard", *(f"contribution-renderers ({i})" for i in range(4))},
    "native-recorded-slam.yml": {"mapping (dynamics_0)", "mapping (lt_changes_0)"},
    "c02-ros2-real-session-calibration.yml": {"recorded"},
    "c00-recorded-history.yml": {"recorded"},
    "c20-c27-recorded-integrity.yml": {"regression"},
    "dataset-program.yml": {"registry-and-recorded-pilots", "native-mrclam", "c01-cross-site", "c19-qwen-r2r"},
    "unified-slam-commissioning.yml": {f"readiness ({p})" for p in ("baseline", "dynnav", "c01_ergo", "c01_manhattan")},
    "live-nav2-contributions.yml": {f"mission ({i})" for i in ("C01", "C03", "C04", "C07")},
    "dedicated-robot-nav2.yml": {"contracts", "compare-c22", "simulation (C22, fixed_target)",
                                *(f"simulation (C{i:02d}, default)" for i in range(1, 27))},
    "c27-live-reference.yml": {"contracts", "simulation"},
}
ALLOWED_SKIPPED = {"web-portal.yml": {"Deploy GitHub Pages"}}


def pages(fetch, path, key, **params):
    rows = []
    for page in range(1, 101):
        query = urlencode(dict(params, per_page=100, page=page))
        data = fetch(f"{path}?{query}")
        items = data[key]
        rows.extend(items)
        if len(items) < 100:
            if len(rows) < data.get("total_count", len(rows)):
                raise ValueError(f"Incomplete pagination: {path}")
            return rows
    raise ValueError(f"Too many API pages: {path}")


def evaluate(fetch, sha):
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Require exact 40-character candidate commit SHA")
    report = {}
    for workflow, required in REQUIRED.items():
        path = f"/repos/{REPO}/actions/workflows/{quote(workflow, safe='')}/runs"
        # Only exact candidate runs, not PR head or unrelated older revisions.
        runs = pages(fetch, path, "workflow_runs", head_sha=sha, event="workflow_dispatch")
        candidates = [r for r in runs if r["head_sha"] == sha and r["event"] == "workflow_dispatch"]
        if not candidates:
            report[workflow] = dict(passed=False, reason="missing exact-SHA manual run")
            continue
        run = max(candidates, key=lambda row: (row["run_number"], row["run_attempt"]))
        row = dict(run_id=run["id"], attempt=run["run_attempt"], status=run["status"],
                   conclusion=run["conclusion"], url=run["html_url"], passed=False)
        report[workflow] = row
        if run["status"] != "completed" or run["conclusion"] != "success":
            row["reason"] = "latest candidate run not successful"
            continue
        # Partial reruns only execute a subset of jobs. Keep the latest
        # execution of each name, but never hide malformed historical receipts
        # or evidence that a deployment ran in any attempt of this run.
        attempt_count = run["run_attempt"]
        if type(attempt_count) is not int or not 1 <= attempt_count <= 100:
            raise ValueError("Invalid run attempt count")
        by_name = {}
        job_attempts = {}
        duplicate_names = False
        wrong_sha, unexpected_deploy = set(), set()
        for attempt in range(1, attempt_count + 1):
            jobs = pages(fetch, f"/repos/{REPO}/actions/runs/{run['id']}/attempts/{attempt}/jobs", "jobs")
            if not jobs:
                raise ValueError(f"Empty job attempt: {run['id']}/{attempt}")
            names = [j["name"] for j in jobs]
            duplicate_names |= len(names) != len(set(names))
            for j in jobs:
                name = j["name"]
                if j["head_sha"] != sha:
                    wrong_sha.add(name)
                if name in ALLOWED_SKIPPED.get(workflow, set()) and (
                        j["status"] != "completed" or j["conclusion"] != "skipped"):
                    unexpected_deploy.add(name)
                by_name[name] = j
                job_attempts[name] = attempt
        missing = sorted(required - set(by_name))
        failed = sorted(j["name"] for j in by_name.values() if j["status"] != "completed" or
                        (j["conclusion"] != "success" and not (
                            j["name"] in ALLOWED_SKIPPED.get(workflow, set()) and j["conclusion"] == "skipped")))
        row.update(missing_jobs=missing, unsuccessful_jobs=failed, wrong_revision_jobs=sorted(wrong_sha),
                   duplicate_job_names=duplicate_names, unexpected_deploy_jobs=sorted(unexpected_deploy),
                   job_attempts=job_attempts)
        row["passed"] = not (missing or failed or wrong_sha or unexpected_deploy or row["duplicate_job_names"])
    return dict(candidate_sha=sha, repository=REPO, passed=all(r["passed"] for r in report.values()),
                workflows=report, scope="Selected software release gates only. No physical safety, peer-review, publication acceptance or deployment claim.")


def api_fetch(path):
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise ValueError("Set GH_TOKEN in the environment with Actions read access")
    req = Request(API + path, headers={"Authorization": "Bearer " + token,
                  "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if args.sha != actual:
        raise SystemExit("Candidate SHA does not match checked-out revision")
    try:
        result = evaluate(api_fetch, actual)
    except (OSError, ValueError, KeyError) as exc:
        # Preserve a failed receipt if the API is unavailable. Never certify unknown status.
        result = dict(candidate_sha=actual, passed=False, error=str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
