"""Synthetic API receipts, not live release certification."""
import copy

import pytest

from scripts.check_release_candidate import REQUIRED, evaluate, pages

SHA = "a" * 40


def fixture():
    runs, jobs = {}, {}
    for i, (workflow, names) in enumerate(REQUIRED.items(), 1):
        runs[workflow] = [dict(id=i, head_sha=SHA, event="workflow_dispatch", run_number=1,
                               run_attempt=1, status="completed", conclusion="success",
                               html_url=f"https://github.com/example/repo/actions/runs/{i}")]
        jobs[i] = [dict(name=name, head_sha=SHA, status="completed", conclusion="success")
                   for name in sorted(names)]

    def fetch(path):
        base, _, query = path.partition("?")
        if "/workflows/" in base:
            rows = runs[base.split("/")[-2]]
            return dict(workflow_runs=rows, total_count=len(rows))
        rows = jobs[int(base.split("/runs/")[1].split("/")[0])]
        return dict(jobs=rows, total_count=len(rows))

    return runs, jobs, fetch


def test_all_required_jobs_at_exact_revision():
    _, _, fetch = fixture()
    assert evaluate(fetch, SHA)["passed"] is True


def test_missing_workflow_and_old_revision():
    runs, _, fetch = fixture()
    runs["paper-build.yml"][0]["head_sha"] = "b" * 40
    report = evaluate(fetch, SHA)
    assert not report["passed"]
    assert report["workflows"]["paper-build.yml"]["reason"] == "missing exact-SHA manual run"


def test_latest_pending_run_cannot_be_hidden_by_earlier_success():
    runs, _, fetch = fixture()
    latest = copy.deepcopy(runs["ci.yml"][0])
    latest.update(run_number=2, status="queued", conclusion=None)
    runs["ci.yml"].append(latest)
    assert not evaluate(fetch, SHA)["passed"]


def test_partial_dedicated_matrix_cannot_certify_release():
    runs, jobs, fetch = fixture()
    i = runs["dedicated-robot-nav2.yml"][0]["id"]
    jobs[i] = [j for j in jobs[i] if j["name"] != "simulation (C22, fixed_target)"]
    report = evaluate(fetch, SHA)
    assert not report["passed"]
    assert "simulation (C22, fixed_target)" in report["workflows"]["dedicated-robot-nav2.yml"]["missing_jobs"]


def test_wrong_revision_and_skipped_required_job():
    runs, jobs, fetch = fixture()
    i = runs["native-recorded-slam.yml"][0]["id"]
    jobs[i][0]["head_sha"] = "b" * 40
    jobs[i][1]["conclusion"] = "skipped"
    report = evaluate(fetch, SHA)
    assert not report["passed"]
    assert report["workflows"]["native-recorded-slam.yml"]["wrong_revision_jobs"]
    assert report["workflows"]["native-recorded-slam.yml"]["unsuccessful_jobs"]


def test_optional_pages_deploy_may_be_skipped():
    runs, jobs, fetch = fixture()
    i = runs["web-portal.yml"][0]["id"]
    jobs[i].append(dict(name="Deploy GitHub Pages", head_sha=SHA, status="completed", conclusion="skipped"))
    assert evaluate(fetch, SHA)["passed"]


def test_api_incomplete_pagination_fails_closed():
    with pytest.raises(ValueError, match="Incomplete pagination"):
        pages(lambda _: {"jobs": [], "total_count": 1}, "/jobs", "jobs")


def test_ref_name_is_not_a_candidate_sha():
    with pytest.raises(ValueError, match="40-character"):
        evaluate(lambda _: {}, "main")
